(() => {
  "use strict";

  const money = cents => (cents / 100).toLocaleString("de-DE", {
    minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: false
  });
  const amount = raw => /^\d{1,5}$/.test(raw) ? Number(raw) : null;
  function price(raw) {
    if (!/^\d{1,6}([.,]\d{1,2})?$/.test(raw)) return null;
    const [euros, cents = ""] = raw.split(/[.,]/);
    return Number(euros) * 100 + Number(cents.padEnd(2, "0"));
  }

  // Work only with the supplied document keys. An unrelated order is never a delivery for B80.
  function match(data, invoices, extra) {
    const records = extra ? [...data.receipts, ["WE4/20", "B80/20", 2]] : data.receipts;
    return data.order.map(([key, ordered, rate]) => {
      const pos = key.split("/")[1];
      const [quantity, charged] = invoices.get(pos);
      const results = [];
      const entries = records.filter(row => row[1] === key);
      const accepted = new Map(entries.map(([code, , count]) => [code, count]));
      const delivered = accepted.size ? [...accepted.values()].reduce((x, y) => x + y, 0) : null;
      if (accepted.size < entries.length) results.push("WE3/20 zweimal im Export, einmal gezählt.");
      if (delivered === null) {
        results.push("Wareneingang offen. WE3/40 gehört zu B81/40. Frage beim Lager nach.");
      } else {
        results.push("Belegt durch " + [...accepted.keys()].join(" und ") + " mit " + delivered + " Stück.");
        if (quantity !== delivered) {
          results.push(Math.abs(quantity - delivered) + " Stück " +
            (quantity > delivered ? "mehr" : "weniger") + " berechnet als eingegangen. Menge im Lager prüfen.");
        }
      }
      if (quantity > ordered) results.push("Die Rechnung überschreitet die Bestellung um " + (quantity - ordered) + " Stück.");
      if (charged !== rate) {
        results.push("Je Stück " + money(Math.abs(charged - rate)) + " € " +
          (charged > rate ? "mehr" : "weniger") + " als bestellt. Preis mit dem Einkauf klären.");
      }
      const ok = delivered === quantity && quantity <= ordered && rate === charged && accepted.size === entries.length;
      return { key, pos, quantity, charged, ordered, rate, delivered, ok, results: results.join(" ") };
    });
  }

  function csv(rows) {
    const header = "Bestellposition;Rechnungszeile;Bestellt;Belegt;Berechnet;Bestellpreis EUR;Rechnungspreis EUR;Prüfstatus;Hinweise";
    return "\ufeff" + [header, ...rows.map(r => [
      r.key, "R91/" + r.pos, r.ordered, r.delivered ?? "offen", r.quantity, money(r.rate),
      money(r.charged), r.ok ? "Passend" : "Klärbedarf", r.results
    ].join(";"))].join("\r\n") + "\r\n";
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { price, amount, match, csv };
    return;
  }
  const form = document.querySelector("[data-beleg]");
  if (!form) return;
  const data = JSON.parse(document.getElementById("belegdaten").textContent);
  const cards = [...form.querySelectorAll("[data-pos]")];
  const result = form.querySelector("#befund");
  const error = form.querySelector(".beleg-error");
  const extra = form.querySelector("#nachtrag");
  const download = form.querySelector("[data-export]");
  let latest;

  function clear() {
    latest = null;
    result.hidden = true;
    error.textContent = "";
    for (const field of form.querySelectorAll("[aria-invalid]")) {
      field.removeAttribute("aria-invalid");
      field.removeAttribute("aria-describedby");
    }
    for (const card of cards) card.querySelector(".beleg-note").hidden = true;
  }

  function submit(event) {
    event.preventDefault();
    clear();
    const invoices = new Map();
    for (const card of cards) {
      const qty = card.querySelector("[data-qty]");
      const rate = card.querySelector("[data-rate]");
      const count = amount(qty.value.trim());
      const cents = price(rate.value.trim());
      if (count === null || cents === null) {
        const field = count === null ? qty : rate;
        error.textContent = "Position " + card.dataset.pos + " · " + (field === qty ?
          "Bitte eine ganze Stückzahl von 0 bis 99999 eintragen." :
          "Bitte einen Nettopreis zwischen 0 und 999999,99 mit höchstens zwei Nachkommastellen eintragen.");
        field.setAttribute("aria-invalid", "true");
        field.setAttribute("aria-describedby", error.id);
        field.focus();
        return;
      }
      invoices.set(card.dataset.pos, [count, cents]);
    }
    latest = match(data, invoices, extra.checked);
    let total = 0;
    const issues = [];
    for (const row of latest) {
      total += row.quantity * row.charged;
      if (!row.ok) issues.push(row.pos);
      const box = form.querySelector('[data-pos="' + row.pos + '"] .beleg-note');
      const label = document.createElement("strong");
      label.textContent = row.ok ? "Passt zur Lieferung" : "Klärbedarf";
      box.replaceChildren(label, row.results);
      box.toggleAttribute("data-ok", row.ok);
      box.hidden = false;
    }
    form.querySelector("[data-total]").textContent = "Bestellung 220,00 € · Rechnung " + money(total) + " € netto";
    form.querySelector("[data-count]").textContent = issues.length ?
      "Klärbedarf bei " + issues.length + " von 4 Positionen (" + issues.join(", ") + "). Beachte die Hinweise an jedem Beleg." :
      "Alle vier Positionen passen zusammen.";
    result.hidden = false;
    result.focus();
  }

  download.addEventListener("click", () => {
    if (!latest) return;
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv(latest)], { type: "text/csv;charset=utf-8" }));
    link.download = "Differenzliste-B80.csv";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  });
  form.addEventListener("submit", submit);
  form.addEventListener("reset", clear);
  form.addEventListener("input", clear);
  error.id = "beleg-fehler";
  for (const field of form.querySelectorAll("input[readonly]")) field.readOnly = false;
  document.querySelector("#muster details").open = false;
  form.querySelector("[data-interactive]").hidden = false;
  form.querySelector("[data-options]").hidden = false;
})();

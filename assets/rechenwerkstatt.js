"use strict";

(() => {
  const number = new Intl.NumberFormat("de-DE", { maximumFractionDigits: 2 });
  const euro = new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR" });
  const fmt = n => number.format(n);

  // Prices are parsed as cents so a rounded float never decides which tariff wins.
  function readValue(source, low, high, money) {
    const s = source.trim();
    if (!(money ? /^\d+(?:[.,]\d{1,2})?$/ : /^\d+$/).test(s)) return null;
    const [whole, part = ""] = s.split(/[.,]/);
    const n = Number(whole) * (money ? 100 : 1) + Number(part.padEnd(2, "0"));
    if (!Number.isSafeInteger(n) || n < low * (money ? 100 : 1) || n > high * (money ? 100 : 1)) return null;
    return n;
  }

  function duration(minutes) {
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    const hours = h ? fmt(h) + (h === 1 ? " Stunde" : " Stunden") : "";
    const rest = m ? m + (m === 1 ? " Minute" : " Minuten") : "";
    return [hours, rest].filter(Boolean).join(" ") || "0 Minuten";
  }

  function zeit({ count, manual, assisted, review }) {
    const before = count * manual;
    const after = count * (assisted + review);
    const difference = before - after;
    return {
      title: difference === 0 ? "Gleicher Zeitaufwand pro Woche" :
        duration(Math.abs(difference)) + (difference > 0 ? " gespart pro Woche" : " mehr pro Woche"),
      explanation: fmt(count) + " × (" + fmt(manual) + " − " + fmt(assisted) + " − " + fmt(review)
        + ") = " + fmt(difference) + " Min. Zeitgewinn pro Woche.",
      bars: [["Ohne KI", before, duration(before)], ["Mit KI und Prüfung", after, duration(after)]],
    };
  }

  function kosten({ requests, baseA, baseB, rateA, rateB }) {
    const monthly = (base, rate) => base + Math.round(requests * rate / 1000);
    const a = monthly(baseA, rateA), b = monthly(baseB, rateB);
    const cost = pennies => euro.format(pennies / 100);
    const bill = (base, rate, total) => cost(base) + " + " + fmt(requests) + " ÷ 1.000 × " + cost(rate) + " = " + cost(total);
    return {
      title: a === b ? "Beide Tarife kosten gleich viel" :
        "Tarif " + (a < b ? "A" : "B") + " ist " + cost(Math.abs(a - b)) + " günstiger",
      explanation: "Monatskosten auf Cent gerundet. A ergibt " + bill(baseA, rateA, a)
        + ". B ergibt " + bill(baseB, rateB, b) + ".",
      bars: [["Tarif A", a, cost(a)], ["Tarif B", b, cost(b)]],
    };
  }

  function lernplan({ weeks, sessions, minutes }) {
    const count = weeks * sessions;
    const learn = Math.floor(minutes / 2), practice = Math.floor(minutes / 3);
    const review = minutes - learn - practice;
    return {
      title: count + (count === 1 ? " Termin" : " Termine") + " mit insgesamt " + duration(count * minutes),
      explanation: fmt(weeks) + " × " + sessions + " × " + minutes + " = " + fmt(count * minutes)
        + " Min. insgesamt. Pro Woche sind es " + fmt(sessions * minutes) + " Min. Teile jeden Termin so auf.",
      bars: [["Lernen", learn], ["Üben", practice], ["Prüfen", review]].map(([label, n]) => [label, n, n + " Min."]),
    };
  }

  function modellvergleich(values) {
    const keys = ["quality", "speed", "cost"];
    const total = keys.reduce((sum, k) => sum + values[k + "Weight"], 0);
    if (total === 0) return { error: "Gib mindestens einem Merkmal ein Gewicht von 1 bis 10." };
    const score = model => keys.reduce((sum, k) => sum + values[k + "Weight"] * values[k + model], 0);
    const a = score("A"), b = score("B");
    return {
      title: a === b ? "Gleichstand bei deiner Gewichtung" : "Modell " + (a > b ? "A" : "B") + " liegt nach deinen Angaben vorn",
      explanation: "Modell A erreicht " + a + " gewichtete Punkte, B erreicht " + b
        + ". Teile beide Summen durch " + total + ", die Summe deiner Gewichte.",
      bars: [["Modell A", a / total], ["Modell B", b / total]].map(([label, n]) => [label, n, fmt(n) + " von 5"]),
      max: 5,
    };
  }

  // Deliberately limited lexical checks. Quoted text and sheet names may contain
  // parentheses, doubled quotes or the literal string "#REF!".
  function formelcheck({ formula }) {
    const input = formula.trim();
    if (input.length > 4096) return { error: "Prüfe einen kürzeren Ausschnitt mit maximal 4.096 Zeichen." };
    if (!input.startsWith("=")) return { error: "Beginne den Formeltext mit einem Gleichheitszeichen (=)." };
    if (input.length === 1) return { error: "Ergänze nach dem Gleichheitszeichen einen Ausdruck." };
    const stack = [];
    let quote = "", quotedAt = 0;
    let outside = "";
    for (let i = 1; i < input.length; i++) {
      const c = input[i];
      if (quote !== "") {
        if (c === quote) {
          if (input[i + 1] === quote) i++;
          else quote = "";
        }
      } else if (c === '"' || c === "'") {
        quote = c;
        quotedAt = i + 1;
        outside += "_";
      } else {
        if (c === "(") stack.push(i + 1);
        if (c === ")" && !stack.pop()) return { error: "Bei Zeichen " + (i + 1) + " fehlt die öffnende Klammer." };
        outside += c;
      }
    }
    if (quote) return { error: "Schließe das " + (quote === "'" ? "einfache" : "doppelte")
      + " Anführungszeichen von Position " + quotedAt + "." };
    if (stack.length) return { error: "Eine schließende Klammer fehlt. Prüfe die Klammer bei Zeichen "
      + stack[stack.length - 1] + "." };
    if (/#(?:REF|BEZUG)!/i.test(outside)) return { error: "Prüfe den ungültigen Zellbezug (#BEZUG! oder #REF!)." };
    if (/[-+:*/^&=<>;]$/.test(outside)) return { error: "Der Ausdruck endet unvollständig. Prüfe das letzte Zeichen." };
    return {
      title: "Keine der geprüften Auffälligkeiten gefunden",
      explanation: "Teste das Ergebnis in Excel mit einem bekannten Wert und einem Grenzfall, etwa 0.",
    };
  }

  const tools = { zeit, kosten, lernplan, modellvergleich, formelcheck };
  if (typeof module !== "undefined" && module.exports) module.exports = { readValue, ...tools };
  if (typeof document === "undefined") return;

  function bars(result) {
    const list = document.createElement("ul");
    const max = result.max || Math.max(1, ...result.bars.map(([, n]) => n));
    for (const [label, value, text] of result.bars) {
      const item = document.createElement("li");
      const caption = document.createElement("span");
      const progress = document.createElement("progress");
      progress.setAttribute("aria-hidden", "true");
      progress.max = max;
      progress.value = value;
      caption.textContent = text;
      item.append(label, caption, progress);
      list.append(item);
    }
    return list;
  }

  for (const block of document.querySelectorAll(".rw-block")) {
    const panel = block.querySelector(".rw-fields");
    const inputs = Array.from(panel.querySelectorAll("[data-key]"));
    const output = block.querySelector('[role="status"]');
    const reset = panel.querySelector(".rw-reset");

    function update() {
      const values = {};
      let firstError = "";
      for (const el of inputs) {
        const key = el.dataset.key;
        el.removeAttribute("aria-invalid");
        el.removeAttribute("aria-describedby");
        if (key === "formula") {
          values[key] = el.value;
          continue;
        }
        const low = Number(el.dataset.low), high = Number(el.dataset.high);
        const cents = el.inputMode === "decimal";
        values[key] = readValue(el.value, low, high, cents);
        if (values[key] === null) {
          el.setAttribute("aria-invalid", "true");
          if (!firstError) {
            const group = el.closest("fieldset:not(.rw-fields)")?.querySelector("legend")?.textContent;
            const label = el.labels[0].textContent.trim();
            firstError = (group ? group + " · " : "") + label + " – bitte "
              + (cents ? "einen Betrag" : "eine ganze Zahl") + " von " + fmt(low) + " bis " + fmt(high)
              + (cents ? " mit maximal zwei Nachkommastellen" : "") + " eingeben. Lass Tausendertrennzeichen weg.";
            el.setAttribute("aria-describedby", output.id);
          }
        }
      }
      const result = firstError ? { error: firstError } : tools[block.id](values);
      output.classList.toggle("rw-check", Boolean(result.error));
      const title = document.createElement("strong");
      if (result.error) {
        if (!firstError && block.id === "modellvergleich") {
          for (const el of inputs.filter(el => el.dataset.key.endsWith("Weight"))) {
            el.setAttribute("aria-invalid", "true");
            el.setAttribute("aria-describedby", output.id);
          }
        }
        title.textContent = result.error;
        output.replaceChildren(title);
        return;
      }
      title.textContent = result.title;
      const message = document.createElement("p");
      message.textContent = result.explanation;
      output.replaceChildren(title, message);
      if (result.bars) output.append(bars(result));
    }
    panel.disabled = false;
    reset.hidden = false;
    reset.addEventListener("click", () => {
      for (const el of inputs) el.value = el.defaultValue;
      update();
    });
    panel.addEventListener("input", update);
    update();
  }
})();

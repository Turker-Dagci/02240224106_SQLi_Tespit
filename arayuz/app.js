"use strict";
const $ = (id) => document.getElementById(id);
const yuzde = (x, n = 1) => "%" + (100 * x).toFixed(n).replace(".", ",");
// Yuvarlama "%100" gösterip kesinlik izlenimi vermesin.
const olasilikYaz = (x) => (x >= 0.9995 ? ">%99,9" : x < 0.0005 ? "<%0,1" : yuzde(x));
const ondalik = (x, n = 4) => x.toFixed(n).replace(".", ",");

// Kullanıcı metni sayfaya her zaman textContent ile girer; HTML olarak yorumlanmaz.
function el(ad, { sinif, metin, ...ozellik } = {}, ...cocuklar) {
  const d = document.createElement(ad);
  if (sinif) d.className = sinif;
  if (metin !== undefined) d.textContent = metin;
  for (const [k, v] of Object.entries(ozellik)) d.setAttribute(k, v);
  d.append(...cocuklar);
  return d;
}

async function istek(yol, secenek = {}) {
  if (secenek.govde) {
    secenek.body = JSON.stringify(secenek.govde);
    secenek.headers = { "Content-Type": "application/json" };
  }
  const yanit = await fetch("/api/" + yol, secenek);
  if (!yanit.ok) throw new Error("Sunucu hatası: " + yanit.status);
  return yanit.status === 204 ? null : yanit.json();
}

/* ---- Ekranlar arası geçiş ---- */
const acilinca = { modeller: modelleriGoster, gecmis: gecmisiYukle };
function ekraniAc() {
  const ad = ["girdi", "sonuc", "modeller", "gecmis"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "girdi";
  document.querySelectorAll(".ekran").forEach((e) => e.classList.toggle("acik", e.id === "ekran-" + ad));
  document.querySelectorAll("nav a").forEach((a) =>
    a.hash === "#" + ad ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  window.scrollTo(0, 0);
  acilinca[ad]?.();
}
addEventListener("hashchange", ekraniAc);

/* ---- 1. Girdi Analiz ---- */
const IKON = {
  bos: "M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z",
  temiz: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
  uyari: "M12 3L2 20h20zM12 10v4M12 17v.5",
  tehlike: "M18 9a6 6 0 0 0-12 0c0 6-2.5 8-2.5 8h17S18 15 18 9M10 21h4M12 1v2M3 3L1.5 5M21 3l1.5 2",
};
function anlikGoster(durum, baslik, metin) {
  $("anlik").dataset.durum = durum;
  $("anlik").querySelector("path").setAttribute("d", IKON[durum]);
  $("anlik-baslik").textContent = baslik;
  $("anlik-metin").textContent = metin;
  $("sorgu").classList.toggle("tehlike", durum === "tehlike");
}
const anlikBos = () => anlikGoster("bos", "Yazmaya başlayın", "Anlık değerlendirme burada görünecek.");

let sayac, denetim;
$("sorgu").addEventListener("input", () => {
  clearTimeout(sayac);
  denetim?.abort(); // eski metnin geç gelen yanıtı yenisinin üstüne yazmasın
  const sorgu = $("sorgu").value;
  $("analiz-et").disabled = !sorgu.trim();
  if (!sorgu.trim()) return anlikBos();
  sayac = setTimeout(async () => {
    denetim = new AbortController();
    try {
      const s = await istek("hizli-kontrol", { method: "POST", govde: { sorgu }, signal: denetim.signal });
      const oran = `Modelin verdiği saldırı olasılığı ${olasilikYaz(s.saldiri_olasiligi)}`;
      if (s.supheli) anlikGoster("tehlike", "Dikkat: SQL Injection şüphesi",
        (s.karar_kaynagi === "kural" ? `Bilinen saldırı kalıbı: ${s.guclu_kaliplar.join(", ")}. ` : "") + oran);
      else if (s.unsurlar.length) anlikGoster("uyari", "Şüpheli unsur var: " + s.unsurlar.join(", "), "Şimdilik saldırı sayılmıyor. " + oran);
      else anlikGoster("temiz", "Şu an tehlike görünmüyor", oran);
    } catch (h) {
      if (h.name !== "AbortError") anlikGoster("bos", "Anlık değerlendirme yapılamadı", h.message);
    }
  }, 200);
});

$("form").addEventListener("submit", async (o) => {
  o.preventDefault();
  $("form-hata").textContent = "";
  $("analiz-et").disabled = true;
  try {
    sonucuGoster(await istek("analiz", { method: "POST", govde: { sorgu: $("sorgu").value } }));
    location.hash = "sonuc";
  } catch (h) {
    $("form-hata").textContent = "Analiz yapılamadı. " + h.message;
  }
  $("analiz-et").disabled = false;
});

/* ---- 2. Analiz Sonuç ---- */
const SEVIYELER = ["Yok", "Düşük", "Orta", "Yüksek", "Kritik"];
const KAYNAK = {
  "model": "Kararı model verdi.",
  "kural": "Kararı bilinen saldırı kalıbı verdi.",
  "model ve kural": "Model ve bilinen saldırı kalıbı aynı sonuca vardı.",
};
const rozet = (seviye) => el("span", { sinif: "rozet s-" + seviye, metin: seviye });

function sonucuGoster(s) {
  $("sonuc-bos").hidden = true;
  $("sonuc-icerik").hidden = false;
  $("karar").className = "karar " + (s.saldiri ? "var" : s.unsurlar.length ? "uyari" : "yok");
  $("karar").replaceChildren(
    s.saldiri ? "SQL Injection saldırısı tespit edildi" : "SQL Injection tespit edilmedi",
    el("small", { metin: s.saldiri ? KAYNAK[s.karar_kaynagi] + " Bu girdi veritabanına ulaşmadan engellenmeli."
      : s.unsurlar.length ? "Model bu girdiyi normal buluyor, ancak aşağıdaki unsurlara dikkat edin."
      : "Model bu girdiyi normal buluyor." }));
  $("guven").textContent = olasilikYaz(s.guven);
  $("guven-cubuk").style.width = 100 * s.guven + "%";
  $("guven-not").textContent = s.karar_kaynagi === "kural"
    ? `Model tek başına bu girdiyi kaçırırdı. Kararı bilinen saldırı kalıbı verdi: ${s.guclu_kaliplar.join(", ")}.`
    : `"${s.saldiri ? "Saldırı" : "Normal"}" kararına duyulan güven.`;
  $("tehlike").replaceChildren(rozet(s.tehlike));
  $("seviyeler").replaceChildren(...SEVIYELER.map((a) =>
    el("li", { metin: a, sinif: "s-" + a + (a === s.tehlike ? " secili" : "") })));

  const parcalar = [];
  let konum = 0;
  // Sunucu konumları Unicode kod noktasıyla sayar, JavaScript dizgileri ise UTF-16 ile.
  const harfler = Array.from(s.sorgu);
  const kes = (a, b) => harfler.slice(a, b).join("");
  for (const p of s.etkili_parcalar) {
    parcalar.push(kes(konum, p.bas));
    const m = el("mark", { metin: kes(p.bas, p.son), title: "Göreli etki " + yuzde(p.etki, 0) });
    m.style.background = `rgba(220, 60, 61, ${0.12 + 0.43 * p.etki})`;
    parcalar.push(m);
    konum = p.son;
  }
  parcalar.push(kes(konum));
  $("sorgu-isaretli").replaceChildren(...parcalar);
  $("isaret-not").textContent = s.etkili_parcalar.length
    ? "Kırmızı parçalar modeli saldırı kararına götürenler; renk koyulaştıkça etkisi artar." : "";

  $("unsurlar").replaceChildren(...(s.unsurlar.length ? s.unsurlar.map((u) =>
    el("li", {}, rozet(u.seviye), el("b", { metin: u.ad }), el("p", { metin: u.aciklama }),
      ...u.bulunan.map((b) => el("code", { metin: b })))) :
    [el("li", { metin: s.saldiri ? "Bilinen bir saldırı kalıbı bulunmadı; karar yukarıda işaretli parçalara dayanıyor."
      : "Şüpheli unsur bulunmadı." })]));
}

/* ---- 3. Model Performans Paneli ---- */
const SUTUNLAR = [
  ["cv_f1", "Çapraz doğr. F1", ondalik], ["f1", "Test F1", ondalik], ["kesinlik", "Kesinlik", ondalik],
  ["duyarlilik", "Duyarlılık", ondalik], ["dogruluk", "Doğruluk", ondalik], ["pr_auc", "PR-AUC", ondalik],
  ["kacan_saldiri", "Kaçan saldırı", String], ["yanlis_alarm", "Yanlış alarm", String],
  ["tahmin_ms", "Tahmin (ms)", (x) => ondalik(x, 1)],
];
async function modelleriGoster() {
  let v;
  try { v = await istek("modeller"); } catch (h) { $("neden").textContent = h.message; return; }
  $("en-iyi").textContent = v.en_iyi_model;
  $("neden").textContent = v.secim_nedeni;
  $("test-bilgi").textContent = `Test kümesi: ${v.test_kaydi.toLocaleString("tr")} kayıt, ` +
    `${v.test_saldiri.toLocaleString("tr")} saldırı. Hiçbiri eğitimde kullanılmadı.`;
  $("model-tablo").replaceChildren(
    el("thead", {}, el("tr", {}, el("th", { metin: "Model" }), ...SUTUNLAR.map(([, b]) => el("th", { sinif: "sayi", metin: b })))),
    el("tbody", {}, ...v.modeller.map((m) => el("tr", { sinif: m.model === v.en_iyi_model ? "en-iyi" : "" },
      el("td", { metin: m.model }), ...SUTUNLAR.map(([k, , bicim]) => el("td", { sinif: "sayi", metin: bicim(m[k]) }))))));
  $("grafik").replaceChildren(hataGrafigi(v.modeller));
}

function hataGrafigi(modeller) {
  const svg = (ad, oz, metin) => {
    const d = document.createElementNS("http://www.w3.org/2000/svg", ad);
    for (const [k, x] of Object.entries(oz)) d.setAttribute(k, x);
    if (metin !== undefined) d.textContent = metin;
    return d;
  };
  const SOL = 160, GEN = 900, SATIR = 62, CUBUK = 20, alt = modeller.length * SATIR;
  const enCok = Math.max(1, ...modeller.flatMap((m) => [m.kacan_saldiri, m.yanlis_alarm]));
  const adim = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find((a) => enCok / a <= 6) ?? enCok;
  const tepe = Math.ceil(enCok / adim) * adim;
  const x = (n) => SOL + (n / tepe) * (GEN - SOL - 50);
  const kok = svg("svg", { viewBox: `0 0 ${GEN} ${alt + 48}`, role: "img",
    "aria-label": "Her modelin test kümesinde kaçırdığı saldırı ve verdiği yanlış alarm sayısı" });
  for (let n = 0; n <= tepe; n += adim) {
    kok.append(svg("line", { x1: x(n), x2: x(n), y1: 0, y2: alt, class: "cizgi" }),
      svg("text", { x: x(n), y: alt + 18, "text-anchor": "middle", class: "eksen" }, n));
  }
  kok.append(svg("text", { x: x(0), y: alt + 40, class: "eksen" }, "Hata sayısı"));
  modeller.forEach((m, i) => {
    const ust = i * SATIR + (SATIR - 2 * CUBUK - 2) / 2;
    kok.append(svg("text", { x: SOL - 12, y: i * SATIR + SATIR / 2 + 5, "text-anchor": "end" }, m.model));
    [["kacan_saldiri", "Kaçan saldırı", "--kacan"], ["yanlis_alarm", "Yanlış alarm", "--alarm"]].forEach(([k, ad, renk], j) => {
      const y = ust + j * (CUBUK + 2), g = svg("g", {}), w = x(m[k]) - SOL, r = Math.min(4, w);
      g.append(
        svg("rect", { x: SOL, y, width: GEN - SOL, height: CUBUK + 2, fill: "transparent" }),
        svg("path", { class: "cubuk", style: `fill:var(${renk})`,
          d: `M${SOL} ${y}h${w - r}q${r} 0 ${r} ${r}v${CUBUK - 2 * r}q0 ${r} ${-r} ${r}h${r - w}z` }),
        svg("text", { x: x(m[k]) + 8, y: y + 15 }, m[k]));
      g.addEventListener("pointermove", (o) => {
        $("ipucu").textContent = `${m.model}: ${m[k]} ${ad.toLocaleLowerCase("tr")}`;
        $("ipucu").hidden = false;
        $("ipucu").style.left = o.clientX + 14 + "px";
        $("ipucu").style.top = o.clientY + 14 + "px";
      });
      g.addEventListener("pointerleave", () => { $("ipucu").hidden = true; });
      kok.append(g);
    });
  });
  return kok;
}

/* ---- 4. Analiz Geçmişi ---- */
let gecmis = [];
async function gecmisiYukle() {
  try { gecmis = await istek("gecmis"); gecmisiGoster(); } catch (h) { $("gecmis-sayi").textContent = h.message; }
}
function gecmisiGoster() {
  const aranan = $("ara").value.trim().toLocaleLowerCase("tr"), tur = $("filtre").value;
  const uyan = gecmis.filter((k) => k.sorgu.toLocaleLowerCase("tr").includes(aranan) && (tur === "" || k.saldiri === (tur === "1")));
  $("temizle").disabled = !gecmis.length;
  $("gecmis-sayi").textContent = gecmis.length ? `${gecmis.length} kayıttan ${uyan.length} tanesi gösteriliyor.` : "";
  $("gecmis-tablo").replaceChildren(
    el("thead", {}, el("tr", {}, ...["Zaman", "Sorgu", "Sonuç", "Güven", "Tehlike"].map((b) => el("th", { metin: b })))),
    el("tbody", {}, ...(uyan.length ? uyan.map((k) => el("tr", {},
      el("td", { metin: new Date(k.zaman).toLocaleString("tr") }), el("td", { metin: k.sorgu }),
      el("td", { metin: (k.saldiri ? "Saldırı" : "Normal") + (k.karar_kaynagi === "kural" ? " (kural)" : "") }), el("td", { metin: olasilikYaz(k.guven) }), el("td", {}, rozet(k.tehlike)))) :
      [el("tr", {}, el("td", { colspan: 5, metin: gecmis.length ? "Aramaya uyan kayıt yok." : "Henüz analiz yapılmadı." }))])));
}
$("ara").addEventListener("input", gecmisiGoster);
$("filtre").addEventListener("change", gecmisiGoster);
$("temizle").addEventListener("click", () => { $("onay").returnValue = ""; $("onay").showModal(); });
$("onay").addEventListener("close", async () => {
  if ($("onay").returnValue !== "sil") return;
  try { await istek("gecmis", { method: "DELETE" }); } catch (h) { $("gecmis-sayi").textContent = h.message; return; }
  gecmisiYukle();
});

anlikBos();
ekraniAc();

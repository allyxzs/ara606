"""Interface-objeto do ARA 606: vitrine vigiada com lupa e sino de diferença."""
import json

from .core import demo_dados

PAGINA = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>ARA 606 — Monitor de Mudanças</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;
background:linear-gradient(#e8dcc3,#d9c8a3);color:#3d2b16;min-height:100vh}
.rua{max-width:980px;margin:0 auto;padding:26px 18px 50px}
.placa{text-align:center;background:#5b3a1e;color:#fdf6e9;border:4px double #d9b878;
padding:14px 10px 10px;letter-spacing:.14em}
.placa h1{margin:0;font-size:30px;font-variant:small-caps}
.placa p{margin:4px 0 0;font-style:italic;letter-spacing:0;color:#ecd9ac}
.toldo{height:54px;background:repeating-linear-gradient(90deg,#2a7f62 0 56px,#fdf6e9 56px 112px);
border-bottom:6px solid #1d5c46;border-radius:0 0 26px 26px/0 0 14px 14px;
box-shadow:0 8px 14px rgba(61,43,22,.35)}
.vitrine{position:relative;background:linear-gradient(160deg,#cfe4e2,#eef6f2 55%,#c4dcd8);
border:12px solid #5b3a1e;border-top:none;padding:26px 22px 20px;
box-shadow:inset 0 0 60px rgba(91,58,30,.25)}
.vitrine:before{content:"";position:absolute;inset:0;pointer-events:none;
background:linear-gradient(115deg,transparent 42%,rgba(255,255,255,.45) 48%,transparent 55%)}
.prateleira{display:flex;gap:16px;flex-wrap:wrap;justify-content:center}
.produto{background:#fffdf6;border:1px solid #cbb98f;width:200px;
padding:14px 12px 12px;text-align:center;box-shadow:0 4px 8px rgba(61,43,22,.2);position:relative}
.produto h3{margin:0 0 8px;font-size:16px;min-height:40px}
.etiqueta{display:inline-block;background:#f4c542;border:1px dashed #8a6d1f;padding:4px 10px;
transform:rotate(-3deg);font-weight:bold;font-size:18px}
.antes{color:#8a7a5c;text-decoration:line-through;font-size:14px;display:block;margin-top:8px}
.var{font-weight:bold}.caiu{color:#2a7f62}.subiu{color:#b3402a}.igual{color:#8a7a5c}
.estoque{font-style:italic;font-size:13px;color:#6b5636}
.sino{position:absolute;top:14px;right:18px;width:64px;height:64px;border-radius:50%;
background:radial-gradient(circle at 35% 30%,#ffe9a8,#d9a441 70%);border:3px solid #8a6d1f;
display:flex;align-items:center;justify-content:center;font-size:28px;cursor:pointer}
.sino.tocando{animation:balança .5s ease-in-out 4}
@keyframes balança{0%,100%{transform:rotate(0)}25%{transform:rotate(14deg)}75%{transform:rotate(-14deg)}}
.lupa{position:absolute;bottom:16px;left:20px;width:110px;height:110px;border-radius:50%;
border:9px solid #8a6d1f;background:rgba(255,255,255,.18);pointer-events:none}
.lupa:after{content:"";position:absolute;width:64px;height:14px;background:#5b3a1e;
border-radius:7px;transform:rotate(45deg);right:-52px;bottom:-18px}
.balcao{background:#7a5230;color:#fdf6e9;margin-top:0;padding:20px 22px;border:12px solid #5b3a1e;border-top:none}
.balcao h2{margin:0 0 6px;font-variant:small-caps;letter-spacing:.08em}
.balcao textarea{width:100%;height:92px;font-family:ui-monospace,monospace;font-size:12px;
background:#fffdf6;border:1px solid #cbb98f;padding:8px}
.duas{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:640px){.duas{grid-template-columns:1fr}}
button{background:#f4c542;border:2px solid #8a6d1f;color:#3d2b16;font-family:inherit;
font-weight:bold;padding:9px 18px;cursor:pointer;margin-top:10px}
#resultado{white-space:pre-wrap;background:#fffdf6;color:#3d2b16;padding:12px;margin-top:12px;
border:1px dashed #8a6d1f;display:none;font-size:14px}
.rodape{text-align:center;font-style:italic;color:#6b5636;margin-top:16px;font-size:13px}
</style></head><body><div class="rua">
<div class="placa"><h1>ARA 606 · Monitor de Mudanças</h1>
<p>a vitrine vigiada — quando o preço muda, o sino toca</p></div>
<div class="toldo"></div>
<div class="vitrine">
<div class="sino" id="sino" title="Sino de diferença">🔔</div>
<div class="prateleira" id="prateleira"></div>
<div class="lupa"></div>
</div>
<div class="balcao">
<h2>Comparar duas capturas</h2>
<p>Cole o HTML/texto de antes e de depois (tudo fica nesta máquina).
Limiar do sino: <input id="limiar" type="number" value="5" min="0" step="0.5" style="width:64px"> %</p>
<div class="duas">
<label>Antes<textarea id="antes"></textarea></label>
<label>Depois<textarea id="depois"></textarea></label>
</div>
<button id="comparar">Olhar pela lupa</button>
<div id="resultado"></div>
</div>
<p class="rodape">Local e privado · 127.0.0.1:6060 · demo com vitrines de exemplo (simulação local, sem rede)</p>
</div>
<script>
const demo = __DEMO_JSON__;
const fmt = v => v==null ? "—" : "R$ " + v.toFixed(2).replace(".", ",");
const prat = document.getElementById("prateleira");
for (const i of demo.itens) {
  const cls = i.variacao_pct > 0 ? "subiu" : i.variacao_pct < 0 ? "caiu" : "igual";
  const sinal = i.variacao_pct==null ? "" :
    (i.variacao_pct>0?"+":"") + i.variacao_pct.toFixed(2).replace(".",",") + "%";
  prat.innerHTML += `<div class="produto"><h3>${i.nome}</h3>
    <span class="etiqueta">${fmt(i.depois)}</span>
    <span class="antes">${fmt(i.antes)}</span>
    <div class="var ${cls}">${sinal}${i.alerta ? " · sino!" : ""}</div>
    <div class="estoque">${i.estoque_depois || i.estado}</div></div>`;
}
if (demo.sino) document.getElementById("sino").classList.add("tocando");
document.getElementById("sino").onclick = e => {
  e.target.classList.remove("tocando"); void e.target.offsetWidth;
  e.target.classList.add("tocando");
};
document.getElementById("comparar").onclick = async () => {
  const r = await fetch("/api/comparar", {method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify({antes: antes.value, depois: depois.value,
      limiar_pct: parseFloat(limiar.value || "5")})});
  const d = await r.json();
  const caixa = document.getElementById("resultado");
  caixa.style.display = "block";
  caixa.textContent = (d.sino ? "🔔 O sino tocou: " : "Silêncio na vitrine: ") +
    d.alertas + " alerta(s), +" + d.linhas_adicionadas + " / −" + d.linhas_removidas +
    " linhas.\n" + d.itens.map(i =>
      `• ${i.nome}: ${fmt(i.antes)} → ${fmt(i.depois)}` +
      (i.variacao_pct==null ? "" : ` (${i.variacao_pct.toFixed(2).replace(".",",")}%)`)).join("\n");
};
</script></body></html>
"""


def pagina() -> str:
    return PAGINA.replace("__DEMO_JSON__", json.dumps(demo_dados(), ensure_ascii=False))

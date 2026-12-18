/* PLAATO Keg Local • Brewers Social Club. Carte Lovelace autonome, sans dépendance. */
(() => {
const tag = "plaato-keg-local";
const keys = {
  sensor: ["poids", "poids_net", "niveau", "tendance", "variation", "debit_remplissage", "derniere_pesee", "etat", "lecture"],
  number: ["capacite", "tare", "densite", "seuil", "reference", "seuil_alerte"],
  binary_sensor: ["connexion", "alerte_remplissage"],
  button: ["zero", "fut_vide", "mode_kg", "etalonnage"],
};
const prompts = {
  zero: "La balance est-elle vide, sans fût, et la lecture stabilisée ? Enregistrer ce zéro et effacer la tare du fût ?",
  fut_vide: "Le fût est-il vide, avec ses raccords et sans tension des tuyaux ? Enregistrer son poids comme tare ?",
  etalonnage: "Après le zéro, avez-vous posé la masse de référence seule et attendu sa stabilisation ? Corriger le coefficient et effacer la tare du fût ?",
  mode_kg: "Demander à la balance de transmettre le poids en kilogrammes ?",
};
const trends = {
  hausse: "En hausse", baisse: "En baisse", stable: "Stable", attente: "En attente", retire: "Fût retiré",
};
const symbol = (d, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;

// Illustration en coupe. Le fût vide et le niveau du liquide sont deux calques séparés.
const steel = `<linearGradient id="steel">
  <stop stop-color="#4a535a"/><stop offset=".045" stop-color="#c1c8cc"/>
  <stop offset=".10" stop-color="#8e999f"/><stop offset=".19" stop-color="#f4f6f7"/>
  <stop offset=".32" stop-color="#c3cdd1"/><stop offset=".48" stop-color="#89969e"/>
  <stop offset=".69" stop-color="#525c68"/><stop offset=".82" stop-color="#727e86"/>
  <stop offset=".93" stop-color="#bac1c8"/><stop offset="1" stop-color="#3b4952"/>
</linearGradient>`;
const keg = `
<svg id="keg" viewBox="0 0 164 222" aria-hidden="true">
  <defs>
    ${steel}
    <linearGradient id="shadow" x2="0" y2="1">
      <stop stop-color="#fff" stop-opacity=".48"/><stop offset=".13" stop-opacity="0"/>
      <stop offset=".72" stop-opacity=".02"/><stop offset="1" stop-opacity=".65"/>
    </linearGradient>
    <linearGradient id="beer" x2=".23" y2="1">
      <stop stop-color="#ffd15c"/><stop offset=".24" stop-color="#ffab23"/>
      <stop offset=".69" stop-color="#dc680e"/><stop offset="1" stop-color="#ab3f08"/>
    </linearGradient>
    <linearGradient id="glass">
      <stop stop-opacity=".54"/><stop offset=".065" stop-opacity="0"/>
      <stop offset=".16" stop-color="#fff" stop-opacity=".21"/>
      <stop offset=".27" stop-opacity="0"/><stop offset=".64" stop-opacity=".04"/>
      <stop offset=".87" stop-opacity=".28"/><stop offset=".95" stop-color="#fff" stop-opacity=".1"/>
      <stop offset="1" stop-opacity=".45"/>
    </linearGradient>
    <radialGradient id="base"><stop stop-opacity=".8"/><stop offset="1" stop-opacity="0"/></radialGradient>
    <path id="vessel" d="M22 46Q22 38 32 36H132Q142 38 142 46V173Q142 186 129 188Q82 193 35 188Q22 186 22 173Z"/>
    <clipPath id="window"><use href="#vessel"/></clipPath>
    <path id="seam" d="M17 0Q82 7 147 0Q152 0 152 5V8Q152 12 147 12Q82 20 17 12Q12 12 12 8V5Q12 0 17 0Z"/>
    <g id="band">
      <use href="#seam" fill="url(#steel)" stroke="#10161a" stroke-width="1.5"/>
      <use href="#seam" fill="url(#shadow)"/>
      <path d="M17 1Q82 8 147 1" stroke="#fff" opacity=".62" fill="none"/>
    </g>
    <path id="skirt" fill-rule="evenodd" d="M16 16Q17 12 23 12Q82 6 141 12Q148 12 148 17V34
      Q82 42 16 34Z M25 19a4 4 0 0 0 0 8l28 1a4 4 0 0 0 0-8Z M139 19a4 4 0 0 1 0 8l-28 1a4 4 0 0 1 0-8Z"/>
  </defs>
  <ellipse cx="82" cy="210" rx="82" ry="12" fill="url(#base)"/>
  <path d="M65 6h34v11H65z" fill="#64717b"/>
  <rect x="61" y="2" rx="2" width="42" height="6" fill="url(#steel)" stroke="#75838c"/>
  <path d="M20 18h124v176H20z" fill="#10151b"/>
  <path d="M16 39Q16 33 22 33h120q6 0 6 6v148H16Z" fill="url(#steel)"/>
  <use href="#vessel" fill="#252c32" stroke="#1b2024" stroke-width="2"/>
  <g clip-path="url(#window)">
    <g id="liquid" transform="translate(0 192)">
      <rect x="18" y="0" width="128" height="156" fill="url(#beer)"/>
      <path d="M18 0Q80 5 146 0" fill="none" stroke="#ffeca1" stroke-width="4"/>
      <g fill="#ffefb8" opacity=".55">
        <circle cx="48" cy="12" r="1"/><circle cx="53" cy="23" r=".7"/><circle cx="64" cy="38" r="1.2"/>
        <circle cx="46" cy="44" r="1.5"/><circle cx="74" cy="21" r="1"/><circle cx="101" cy="34" r=".8"/>
        <circle cx="97" cy="8" r="1.5"/><circle cx="93" cy="56" r="1.1"/><circle cx="109" cy="66" r=".8"/>
        <circle cx="37" cy="71" r="1.2"/><circle cx="80" cy="78" r="1.6"/><circle cx="52" cy="92" r="1"/>
        <circle cx="83" cy="96" r=".7"/><circle cx="105" cy="99" r=".8"/><circle cx="63" cy="119" r="1.4"/>
        <circle cx="103" cy="134" r="1.5"/><circle cx="41" cy="141" r="1.3"/><circle cx="72" cy="130" r=".8"/>
      </g>
    </g>
    <use href="#vessel" fill="url(#glass)"/>
    <path fill="none" stroke="#fff" opacity=".64" stroke-width="1.5"
      d="M114 51h16m-8 7h8m-8 7h8m-8 7h8m-8 7h8m-16 7h16m-8 7h8m-8 7h8m-8 7h8m-8 7h8m-16 7h16m-8 7h8m-8 7h8m-8 7h8m-8 7h8m-16 7h16m-8 7h8m-8 7h8m-8 7h8"/>
  </g>
  <use href="#skirt" fill="url(#steel)" stroke="#879299" stroke-width=".8"/>
  <use href="#skirt" fill="url(#shadow)"/>
  <use href="#band" y="30"/><use href="#band" y="71"/><use href="#band" y="138"/>
  <path d="M16 189h132v13Q148 215 82 215Q16 215 16 202Z" fill="url(#steel)" stroke="#242b33"/>
  <path d="M16 189h132v13Q148 215 82 215Q16 215 16 202Z" fill="url(#shadow)"/>
  <use href="#band" y="181"/>
  <path d="M21 205Q82 219 143 205" stroke="#141a1e" fill="none" opacity=".55" stroke-width="3"/>
</svg>`;

const css = `
:host{display:block;container-type:inline-size}
*{box-sizing:border-box}
[hidden]{display:none!important}
ha-card{
  --muted:#a9b5c2;--line:#ffffff20;--gold:#ffbf56;--mint:#72e6bb;
  --pad:clamp(15px,5cqw,26px);
  display:block;position:relative;overflow:hidden;
  color:#f6f7f9;font:500 14px/1.35 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;
  font-variant-numeric:tabular-nums;letter-spacing:normal;color-scheme:dark;
  background:radial-gradient(ellipse at 18% 0%,#242c33,transparent 58%),#151a20;
  border:1px solid #ffffff20;border-radius:20px;box-shadow:0 6px 20px #0001
}
.wrap{max-width:620px;margin:auto;padding:0 var(--pad)}
button{
  display:flex;align-items:center;justify-content:center;gap:7px;
  min-height:44px;min-width:0;background:transparent;color:inherit;border:0;
  padding:0;cursor:pointer;font:inherit;letter-spacing:inherit;text-align:inherit;border-radius:8px;
  -webkit-tap-highlight-color:transparent
}
button:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
button:disabled{opacity:.42;cursor:default}
button:not(:disabled):hover{color:var(--gold)}
header,footer,.metric,.session,.state,.line,.settings,.row,.notice,.link{display:flex;align-items:center}
header,footer,.line,.row{justify-content:space-between}
header{gap:10px;padding:calc(var(--pad)*.84) 0;border-bottom:1px solid var(--line)}
.brand{color:var(--gold);width:32px;flex-shrink:0}
.name{margin-right:auto;min-width:0}
.label,.eyebrow{font-size:clamp(10px,2.7cqw,12px);letter-spacing:.11em;font-weight:650;text-transform:uppercase;color:var(--muted)}
.eyebrow{font-size:10px;letter-spacing:.15em;color:var(--gold)}
#title{font-size:clamp(18px,4.7cqw,24px);font-weight:680;line-height:1.2;letter-spacing:-.025em;margin:4px 0 0;overflow-wrap:anywhere}
.link{gap:7px;color:var(--mint);font-size:12px;white-space:nowrap}
.link:before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor;box-shadow:0 0 0 4px #72e6bb12}
.link.off{color:#ff9e95}
.hero{display:grid;grid-template-columns:42% 52%;gap:6%;align-items:center;padding:clamp(16px,5.75cqw,30px) 0}
#keg{display:block;width:100%;max-width:186px;justify-self:center}
#keg.empty{opacity:.58;filter:grayscale(1)}
#liquid{transition:transform .35s ease-out}
.readings{min-width:0}
#volume{font-size:clamp(36px,12.4cqw,68px);font-weight:720;letter-spacing:-.055em;line-height:1.2}
#volume.long{font-size:clamp(29px,10.2cqw,55px)}
.large{width:100%;display:flex;flex-flow:column;align-items:start;gap:3px}
.unit{font-size:.51em;font-weight:500;letter-spacing:0;margin-left:.23em;color:var(--muted)}
.line{font-size:clamp(13px,3.55cqw,16px);color:var(--muted);gap:4px;flex-wrap:wrap}
#level{color:var(--gold);font-weight:700}
.meter{height:5px;border-radius:20px;background:#ffffff20;overflow:hidden;margin:6px 0 8px}
#progress{width:0;height:100%;background:var(--gold);transition:width .35s ease-out}
.session{gap:6px;flex-wrap:wrap;justify-content:space-between;margin-top:clamp(14px,4.5cqw,25px);font-size:clamp(12px,3.25cqw,16px)}
.state{gap:5px;color:var(--muted);font-weight:620}
.state[data-trend="hausse"]{color:var(--mint)}
.state[data-trend="baisse"]{color:#ffad6a}
.state[data-trend="baisse"] svg{transform:scaleY(-1)}
.change{color:var(--muted);margin:7px 0 0;font-size:13px}
#delta{font-weight:640;white-space:nowrap}
#flowLine{width:100%;margin:7px 0 -7px;display:flex;justify-content:space-between;align-items:center;
  flex-wrap:wrap;gap:4px;border-top:1px solid var(--line);border-radius:0;font-size:clamp(12px,3.3cqw,16px)}
#flowLine span:first-child{color:var(--muted)}
#flowLine b{font-size:1.16em;letter-spacing:-.02em}
#flowLine .unit{font-size:.92em}
#flowLine .reading{white-space:nowrap}
.stats{border:1px solid var(--line);border-radius:14px;display:grid;grid-template-columns:1fr 1fr;padding:15px 0;background:#ffffff04}
.metric{gap:clamp(7px,2.4cqw,14px);border-radius:0;text-align:left}
.metric+.metric{border-left:1px solid var(--line)}
.metric svg{width:clamp(20px,5.5cqw,26px);color:var(--gold);flex-shrink:0}
.metric .label{display:block;font-size:clamp(10px,2.65cqw,12px);letter-spacing:.085em}
.metric b{display:block;font-weight:645;font-size:clamp(20px,5.65cqw,30px);letter-spacing:-.035em;line-height:1.25;margin-top:3px}
.metric .unit{font-size:.65em}
#alarm{margin-top:12px;padding:12px 14px 0;border-radius:14px;border:1px solid var(--line);
  background:#ffffff04}
.alarm-row{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.alarm-label{display:flex;align-items:center;gap:10px;font-size:clamp(13px,3.45cqw,16px);font-weight:620}
.alarm-label svg{color:var(--gold);flex-shrink:0}
#alarmState{display:block;color:var(--muted);font-size:clamp(12px,3cqw,14px);font-weight:500;margin-top:3px}
#alarm.reached{background:#ff75431c;border-color:#ff9968}
#alarm.reached #alarmState,#alarm.reached .alarm-label svg{color:#ffb791;font-weight:720}
.editor{display:flex;align-items:center;justify-content:center;gap:2px;background:#0f1419;
  border:1px solid var(--line);border-radius:10px}
.editor button{width:42px;font-size:22px;font-weight:520;color:var(--gold)}
.editor label{display:flex;align-items:center;gap:4px;padding-right:6px;color:var(--muted)}
#limit{width:3.3em;padding:6px 0;border:none;border-bottom:1px dotted #ffffff50;background:none;color:#f6f7f9;
  border-radius:0;text-align:center;font-family:inherit;
  font-size:clamp(16px,4cqw,20px);font-weight:650;font-variant-numeric:tabular-nums}
#limit:focus{outline:2px solid var(--gold);outline-offset:1px;border-radius:6px}
#sound{width:100%;margin:11px 0 0;border-top:1px solid var(--line);border-radius:0;
  font-size:clamp(13px,3.45cqw,15px);color:#e5e9ef}
#sound[aria-pressed="true"]{color:var(--mint)}
#sound svg{flex-shrink:0}
footer{padding:7px 0;gap:10px;color:var(--muted);font-size:13px}
#time,.settings{gap:7px;line-height:1.45}
#time svg{flex-shrink:0}
#time.old{color:var(--gold)}
.settings{color:#e5e9ef}
#drawer{padding:0 0 var(--pad);border-top:1px solid var(--line)}
.row{width:100%;padding:0 5px;flex-wrap:wrap;gap:6px;border-bottom:1px solid #ffffff0f;border-radius:0;min-height:44px}
.row span:first-child{color:var(--muted)}
.row svg{flex-shrink:0}
.row span+span{display:flex;align-items:center;gap:8px}
.actions{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:15px}
details{margin-top:14px;color:var(--muted)}
summary{cursor:pointer;line-height:2.2}
details .row,details button{color:#e5e9ef}
details p{font-size:13px;margin:12px 0}
details>button[data-command]{color:var(--gold);width:100%;border:1px solid var(--line)}
.actions button,.notice button{border:1px solid var(--line);padding:6px 10px;background:#ffffff07}
.notice{color:var(--gold);font-size:14px;padding:12px 0;margin:-7px 0 8px;gap:12px;flex-wrap:wrap;justify-content:space-between;overflow-wrap:anywhere}
.notice span{flex:1 1 120px}
#feedback{margin:0 0 14px;color:var(--gold);overflow-wrap:anywhere}
@container(max-width:360px){
  header{gap:7px}.brand{width:26px}.eyebrow{font-size:9px;letter-spacing:.10em}
  footer,.link{font-size:12px}.metric svg{display:none}.session{margin-top:11px}
  .line{font-size:12px}.hero{gap:5%;grid-template-columns:40% 55%}
  .alarm-label svg{display:none}#alarm{padding:10px 9px 0}.editor button{width:38px}
}
@container(max-width:325px){
  .alarm-label,.editor{width:100%;justify-content:space-between}
  .alarm-label span:first-of-type{flex:1}
  .alarm-label svg{display:block}
  #alarmState{display:inline;margin-left:9px}
}
@container(max-width:290px){
  .brand,.eyebrow{display:none}.hero{grid-template-columns:1fr;gap:10px}
  #keg{width:94px}.stats{grid-template-columns:1fr;gap:12px}.metric+.metric{border:0}
  footer,header{flex-wrap:wrap}.actions{grid-template-columns:1fr}
}
@media(prefers-reduced-motion:reduce){#liquid,#progress{transition:none}}
`;

const chevron = symbol("M9 6l6 6-6 6", 14);
const template = `
<style>${css}</style>
<ha-card>
<div class="wrap">
  <header>
    <svg class="brand" viewBox="0 0 36 42" stroke="currentColor" fill="none" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">
      <path d="M18 6q0-4 5-4M18 6Q10 10 8 16l10-4 10 4Q26 10 18 6Z"/>
      <path d="M12 14Q3 16 3 26q6-1 10-5M24 14q9 2 9 12-6-1-10-5M18 12l-6 8 6 6 6-6Z"/>
      <path d="M8 25q-2 5 0 9 6-2 10-8 4 6 10 8 2-4 0-9M11 33l7 7 7-7"/>
    </svg>
    <div class="name"><div class="eyebrow">Brewers Social Club</div><h2 id="title"></h2></div>
    <span id="link" class="link"></span>
  </header>
  <section class="hero">
    ${keg}
    <div class="readings">
      <button class="large" data-info="volume" title="Historique du volume">
        <span class="label">Volume restant</span>
        <span id="volume"><span id="litres"></span><span class="unit">L</span></span>
      </button>
      <div class="meter" aria-hidden="true"><div id="progress"></div></div>
      <div class="line"><span id="level"></span><span id="capacity"></span></div>
      <div class="session">
        <span class="state" id="direction">
          <span id="arrow">${symbol("M4 19 19 4M6 4h13v13",16)}</span>
          <span id="trend"></span>
        </span>
        <span id="delta"></span>
      </div>
      <div id="last" class="change" hidden></div>
      <button id="flowLine" data-info="debit_remplissage" title="Débit de remplissage" hidden>
        <span>Débit</span>
        <span class="reading"><b id="flow"></b><span class="unit">L/min</span></span>
      </button>
    </div>
  </section>
  <div id="warning" class="notice" role="status" hidden>
    <span id="note"></span>
    <button data-command="mode_kg" hidden>Passer en kg</button>
    <button data-command="zero" hidden>Régler le zéro</button>
    <button data-command="fut_vide" hidden>Peser le fût vide</button>
  </div>
  <section class="stats">
    <button class="metric" data-info="poids">
      ${symbol("M4 4h16a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM6 9q6-4 12 0l-2 4H8ZM12 13l1.5-3",25)}
      <span><span class="label">Poids total</span><b><span id="gross"></span><span class="unit">kg</span></b></span>
    </button>
    <button class="metric" data-info="poids_net">
      ${symbol("M12 2C10 6 5 10 5 15a7 7 0 0 0 14 0C19 10 14 6 12 2ZM8.5 15a3.5 3.5 0 0 0 3.5 3.5",25)}
      <span><span class="label">Poids net</span><b><span id="net"></span><span class="unit">kg</span></b></span>
    </button>
  </section>
  <section id="alarm" hidden>
    <div class="alarm-row">
      <label for="limit" class="alarm-label">
        ${symbol("M4 17h16l-2-3V9a6 6 0 0 0-12 0v5ZM10 20q2 3 4 0M12 3V1",22)}
        <span>Seuil d’alerte<span id="alarmState"></span></span>
      </label>
      <div class="editor">
        <button id="less" aria-label="Retirer 0,1 L au seuil">−</button>
        <label><input id="limit" role="spinbutton" aria-label="Seuil d’alerte en litres" aria-valuemin="0"
          type="text" inputmode="decimal" enterkeyhint="done" autocomplete="off" maxlength="6" title="0 L désactive l’alerte">L</label>
        <button id="more" aria-label="Ajouter 0,1 L au seuil">+</button>
      </div>
    </div>
    <button id="sound" aria-pressed="false">
      ${symbol("M3 9h4l5-4v14l-5-4H3ZM16 8a6 6 0 0 1 0 8M19 5a10 10 0 0 1 0 14",18)}
      <span id="soundLabel">Activer et tester le son</span>
    </button>
  </section>
  <footer>
    <button data-info="derniere_pesee" id="time">${symbol("M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2",16)}<span id="stamp"></span></button>
    <button class="settings" id="settings" aria-controls="drawer" aria-expanded="false">${symbol("M3 7h5m5 0h8M3 17h9m5 0h4M8 7a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0Zm4 10a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0Z",17)}Réglages</button>
  </footer>
  <section id="drawer" hidden>
    <div class="row"><span>État</span><span id="status"></span></div>
    <div class="row"><span>Lecture PLAATO</span><span id="raw"></span></div>
    <button class="row" data-info="capacite"><span>Capacité du fût</span><span><b id="litreMax"></b>${chevron}</span></button>
    <button class="row" data-info="tare"><span>Tare du fût</span><span><b id="tare"></b>${chevron}</span></button>
    <button class="row" data-info="densite"><span>Masse volumique</span><span><b id="density"></b>${chevron}</span></button>
    <button class="row" data-info="seuil" hidden><span>Seuil de variation</span><span><b id="threshold"></b>${chevron}</span></button>
    <div class="actions">
      <button data-command="zero">Régler le zéro</button>
      <button data-command="fut_vide">Peser le fût vide</button>
    </div>
    <details id="calibration" hidden>
      <summary>Étalonnage par masse connue</summary>
      <p>Réglez le zéro à vide. Posez ensuite la masse de référence seule, puis attendez une pesée stable. Après l’étalonnage, pesez de nouveau le fût vide.</p>
      <button class="row" data-info="reference"><span>Masse de référence</span><span><b id="reference"></b>${chevron}</span></button>
      <button data-command="etalonnage">Étalonner la balance</button>
    </details>
  </section>
  <div id="feedback" role="status" hidden></div>
</div>
</ha-card>`;

const missing = value => value == null || value === "" || ["unknown", "unavailable"].includes(value);
const fmt = (val, min = 2, max = min) => val == null ? "—" :
  val.toLocaleString("fr-FR", {minimumFractionDigits:min, maximumFractionDigits:max});
const signed = value => value == null ? "—" :
  (value > 0 ? "+" : value < 0 ? "−" : "") + fmt(Math.abs(value), 2, 3) + " L";

const factors = {
  kg: {"kg":1, "g":.001, "lb":.45359237, "lbs":.45359237, "oz":.028349523125},
  L: {"L":1, "l":1, "mL":.001, "ml":.001, "gal":3.785411784, "fl. oz.":.0295735295625},
  "L/min": {"L/min":1,"l/min":1,"L/h":1/60,"L/s":60,"gal/min":3.785411784,"m³/h":1000/60},
};

class PlaatoKegCard extends HTMLElement {
  constructor() {
    super();
    // Seule la structure statique est injectée. Les valeurs HA sont toujours du texte.
    this.attachShadow({mode:"open"}).innerHTML = template;
    this.el = Object.fromEntries([...this.shadowRoot.querySelectorAll("[id]")].map(e => [e.id, e]));
    this.commands = [...this.shadowRoot.querySelectorAll("[data-command]")];
    this.el.settings.onclick = () => {
      this.el.drawer.hidden = !this.el.drawer.hidden;
      this.el.settings.setAttribute("aria-expanded", String(!this.el.drawer.hidden));
    };
    this.shadowRoot.querySelectorAll("[data-info]").forEach(b => {
      b.onclick = () => {
        const entityId = this.ids[b.dataset.info];
        if (!this.preview && this._hass?.states?.[entityId]) {
          this.dispatchEvent(new CustomEvent("hass-more-info", {
            detail:{entityId}, bubbles:true, composed:true,
          }));
        }
      };
    });
    this.commands.forEach(b => { b.onclick = () => this._press(b); });
    const {less, more, limit, sound} = this.el;
    less.onclick = () => this._setLimit(-1);
    more.onclick = () => this._setLimit(1);
    limit.onfocus = () => { this._edited = false; limit.select(); };
    limit.oninput = () => { this._edited = true; };
    limit.onblur = () => {
      if (this._edited) this._setLimit(0);
      this._edited = false;
      this._render();
    };
    limit.onkeydown = event => {
      if (event.key === "Escape") {
        this._edited = false;
        limit.value = fmt(this._shownLimit, 1);
        limit.blur();
      } else if (event.key === "Enter") {
        event.preventDefault();
        limit.blur();
      } else if (["ArrowUp", "ArrowDown"].includes(event.key)) {
        event.preventDefault();
        this._setLimit(event.key === "ArrowUp" ? 1 : -1);
      }
    };
    sound.onclick = () => this._toggleAudio();
  }

  static getStubConfig(hass) {
    return {entity: Object.keys(hass?.states || {}).find(id => /^sensor\.plaato_keg_\d+_volume$/.test(id))
      || "sensor.plaato_keg_1_volume"};
  }
  getCardSize() { return 12; }
  getGridOptions() { return {columns:12, min_columns:9, rows:"auto"}; }
  setConfig(config) {
    const entity = config.entity || "sensor.plaato_keg_1_volume";
    const prefix = config.prefix || /^sensor\.(.+)_volume$/.exec(entity)?.[1];
    if (!/^sensor\.[a-z0-9_]+$/.test(entity) || !prefix || !/^[a-z0-9_]+$/.test(prefix))
      throw new Error("Indiquez un capteur de volume et, s’il a été renommé, son préfixe dans « prefix ».");
    this._stale = Number(config.stale_after ?? 120);
    if (!Number.isFinite(this._stale) || this._stale < 1)
      throw new Error("Indiquez un délai stale_after positif, en secondes.");
    this._lastAlarm = null;
    this._edited = false;
    this._draft = null;
    this.ids = {volume:entity};
    for (const [domain, names] of Object.entries(keys)) {
      for (const name of names) {
        const id = config.entities?.[name] || domain + "." + prefix + "_" + name;
        if (!String(id).startsWith(domain + ".") || !/^[a-z_]+\.[a-z0-9_]+$/.test(id))
          throw new Error("Identifiant invalide pour « " + name + " ».");
        this.ids[name] = id;
      }
    }
    const index = /_(\d+)$/.exec(prefix)?.[1];
    this.el.title.textContent = config.title || "PLAATO Keg" + (index ? " · " + index.padStart(2, "0") : "");
    this._feedback("");
    this._render();
  }

  set hass(hass) {
    const prev = this._hass;
    this._hass = hass;
    if (prev?.connection !== hass.connection) this._lastAlarm = null;
    if (this.ids && (!prev || prev.connection !== hass.connection || prev.connected !== hass.connected ||
      Object.values(this.ids).some(id => prev.states[id] !== hass.states[id]))) this._render();
  }
  set preview(value) {
    this._preview = !!value;
    if (this._preview) this._closeAudio();
    this._lastAlarm = null;
    this._render();
  }
  get preview() { return this._preview; }
  connectedCallback() {
    this._lastAlarm = null;
    this._timer = setInterval(() => this._render(), 10000);
    this._render();
  }
  disconnectedCallback() {
    clearInterval(this._timer);
    clearTimeout(this._ackTimer);
    this._lastAlarm = null;
    this._draft = null;
    this._closeAudio();
    clearTimeout(this._hide);
    this._feedback("");
  }

  // Saisie en litres avec point ou virgule. Sérialiser les appels si les touches
  // sont répétées avant que le serveur ait confirmé la première modification.
  async _setLimit(step) {
    const field = this.el.limit;
    if (this.preview || field.disabled || !this.isConnected || this._shownLimit == null) return;
    const text = field.value.trim().replace(",", ".");
    const value = Number(text);
    if (!/^(?:\d+(?:\.\d*)?|\.\d+)$/.test(text) || value > this._maxLimit ||
      Math.abs(Math.round(value * 10) - value * 10) > 1e-7) {
      field.value = fmt(this._shownLimit, 1);
      this._feedback("Saisis entre 0 et " + fmt(this._maxLimit, 0, 1) + " L, par pas de 0,1 L.");
      return;
    }
    const next = Math.min(this._maxLimit, Math.max(0, (Math.round(value * 10) + step) / 10));
    field.value = fmt(next, 1);
    if (next === this._shownLimit) return;
    clearTimeout(this._ackTimer);
    this._draft = next;
    this._render();
    if (this._writing) return;
    this._writing = true;
    const id = this.ids.seuil_alerte;
    try {
      while (this._draft != null && id === this.ids.seuil_alerte && this.isConnected && !this.preview) {
        const target = this._draft;
        await this._hass.callService("number", "set_value", {entity_id:id, value:target});
        if (this._draft === target) break;
      }
      this._ackTimer = setTimeout(() => {
        this._draft = null;
        this._render();
      }, 3000);
    } catch (error) {
      this._draft = null;
      this._feedback(error?.message || "Le seuil n’a pas pu être enregistré.");
    } finally {
      this._writing = false;
      this._render();
    }
  }

  // Le contexte audio est créé à la demande sur ce seul écran. Aucun son
  // n’est programmé en arrière-plan pour une lecture après reconnexion.
  _closeAudio() {
    const audio = this._audio;
    this._audio = null;
    this._starting = false;
    if (audio) {
      audio.onstatechange = null;
      if (audio.state !== "closed") audio.close().catch(() => {});
    }
  }
  _chime() {
    const audio = this._audio;
    if (!this.isConnected || this.preview || audio?.state !== "running") return;
    const tone = audio.createOscillator();
    const gain = audio.createGain();
    const now = audio.currentTime;
    tone.frequency.setValueAtTime(784, now);
    tone.frequency.setValueAtTime(1046.5, now + .19);
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(.22, now + .015);
    gain.gain.setValueAtTime(.22, now + .44);
    gain.gain.exponentialRampToValueAtTime(.0001, now + .76);
    tone.connect(gain).connect(audio.destination);
    tone.onended = () => { tone.disconnect(); gain.disconnect(); };
    tone.start(now);
    tone.stop(now + .78);
  }
  async _toggleAudio() {
    if (!this.isConnected || this.preview || this._starting) return;
    const disable = this._audio?.state === "running";
    this._closeAudio();
    if (disable) { this._render(); return; }
    let audio, timer;
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      audio = this._audio = new Audio();
      this._starting = true;
      audio.onstatechange = () => this._render();
      this._render();
      await Promise.race([
        audio.resume(),
        new Promise((_, reject) => { timer = setTimeout(reject, 3000); }),
      ]);
      if (this._audio !== audio) return;
      if (audio.state !== "running") throw new Error();
      this._chime();
    } catch {
      if (audio && this._audio !== audio) return;
      this._closeAudio();
      this._feedback("Son indisponible. Autorise l’audio dans le navigateur, puis réessaie.");
    } finally {
      clearTimeout(timer);
      if (this._audio === audio) this._starting = false;
      this._render();
    }
  }

  _feedback(message) {
    clearTimeout(this._hide);
    this.el.feedback.textContent = message;
    this.el.feedback.hidden = !message;
    if (message) this._hide = setTimeout(() => this._feedback(""), 6000);
  }
  async _press(button) {
    const key = button.dataset.command;
    if (this.preview || this._sending || button.disabled || !Object.hasOwn(prompts, key)) return;
    const ref = key === "etalonnage" ? "\nRéférence de " + this.el.reference.textContent : "";
    if (!window.confirm(this.el.title.textContent + ref + "\n\n" + prompts[key])) return;
    this._sending = true;
    this._render();
    try {
      await this._hass.callService("button", "press", {entity_id:this.ids[key]});
      this._feedback(key === "mode_kg" ? "Demande envoyée. En attente de la balance." : "Commande envoyée. Vérifiez la mesure.");
    } catch (error) {
      this._feedback(error?.message || "Commande refusée. Vérifiez la connexion et les droits.");
    } finally {
      this._sending = false;
      this._render();
    }
  }

  _render() {
    if (!this.ids || !this._hass) return;
    const node = this.el;
    const obj = key => this._hass.states[this.ids[key]];
    const state = key => obj(key)?.state;
    const num = (key, unit) => {
      const value = state(key);
      if (missing(value) || !Number.isFinite(+value)) return null;
      const label = obj(key)?.attributes?.unit_of_measurement;
      const scale = label && unit ? factors[unit][label] : 1;
      return typeof scale === "number" ? +value * scale : null;
    };
    const write = (key, value) => {
      if (node[key].textContent !== value) node[key].textContent = value;
    };
    const connected = this._hass.connected !== false && this._hass.connection?.connected !== false;
    const linked = connected && state("connexion") === "on";
    const live = (key, unit) => linked ? num(key, unit) : null;
    const raw = live("lecture", "kg");
    const volume = live("volume", "L");
    const capacity = num("capacite", "L");
    const level = live("niveau") ?? (volume != null && capacity > 0 ? 100 * volume / capacity : null);
    const pct = Math.max(0, Math.min(100, level ?? 0));
    const delta = live("variation", "L");
    const status = missing(state("etat")) ? "" : state("etat");
    const trend = linked && Object.hasOwn(trends, state("tendance")) ? state("tendance") : "attente";
    const moving = ["hausse", "baisse"].includes(trend) && volume != null;
    const current = new Date();
    const last = new Date(state("derniere_pesee"));
    const valid = Number.isFinite(last.getTime());
    const age = Math.max(0, (current - last) / 1000);
    const stale = linked && valid && age >= this._stale;
    const time = valid ? last.toLocaleTimeString("fr-FR") : "";
    const when = age < 60 ? Math.floor(age) + " s" : age < 3600 ? Math.floor(age/60) + " min" :
      age < 86400 ? Math.floor(age/3600) + " h" : Math.floor(age/86400) + " j";
    const sameDay = valid && current.toDateString() === last.toDateString();
    const stamp = !valid ? "Aucune pesée" : stale ? "Dernière pesée il y a " + when :
      "Pesée à " + time + (sameDay ? "" : " · " + last.toLocaleDateString("fr-FR"));
    write("stamp", stamp);
    node.time.title = valid ? last.toLocaleString("fr-FR") : "";
    node.time.classList.toggle("old", stale);
    write("link", linked ? "En ligne" : "Hors ligne");
    node.link.classList.toggle("off", !linked);
    write("litres", fmt(volume));
    node.volume.classList.toggle("long", Math.abs(volume) >= 100);
    write("level", fmt(level, 0, 1) + " %");
    write("capacity", "sur " + fmt(capacity, 0, 2) + " L");
    node.progress.style.width = pct + "%";
    node.keg.classList.toggle("empty", level == null);
    node.liquid.setAttribute("transform", "translate(0 " + (192 - pct * 1.56) + ")");
    write("gross", fmt(live("poids","kg"), 2, 3));
    write("net", fmt(live("poids_net","kg"), 2, 3));
    write("status", status || "—");
    write("raw", fmt(raw, 2, 3) + " kg");
    write("litreMax", fmt(capacity, 0, 2) + " L");
    write("tare", fmt(num("tare","kg"), 2, 3) + " kg");
    write("density", fmt(num("densite"), 3, 4) + " kg/L");
    node.threshold.closest("button").hidden = !obj("seuil");
    node.calibration.hidden = !obj("reference") || !obj("etalonnage");
    write("threshold", fmt(num("seuil"), 0) + " g");
    write("reference", fmt(num("reference", "kg"), 2, 3) + " kg");
    node.direction.dataset.trend = moving && !stale ? trend : "autre";
    node.arrow.hidden = !moving || stale;
    write("trend", !linked ? "Indisponible" : stale ? "Mesure ancienne" :
      trend === "retire" ? trends.retire : volume == null ? trends.attente : trends[trend]);
    write("delta", moving && !stale && delta != null ? signed(delta) : "");
    node.last.hidden = trend !== "stable" || delta == null || volume == null || stale;
    write("last", "Dernière variation " + signed(delta));

    node.flowLine.hidden = !obj("debit_remplissage");
    const flow = stale ? null : live("debit_remplissage", "L/min");
    write("flow", fmt(flow));
    const limit = num("seuil_alerte", "L");
    const max = Number(obj("seuil_alerte")?.attributes?.max);
    this._maxLimit = max > 0 ? Math.min(capacity ?? max, max) : capacity;
    if (!this._writing && this._draft === limit) this._draft = null;
    this._shownLimit = this._draft ?? limit;
    const locked = !!this.preview || !connected || limit == null || !(this._maxLimit > 0);
    node.alarm.hidden = !obj("seuil_alerte") && !obj("alerte_remplissage");
    if (this.shadowRoot.activeElement !== node.limit || !this._edited || locked)
      node.limit.value = fmt(this._shownLimit, 1);
    node.limit.disabled = locked;
    node.limit.setAttribute("aria-valuemax", String(this._maxLimit ?? 0));
    node.limit.setAttribute("aria-valuenow", String(this._shownLimit ?? 0));
    node.less.disabled = locked || this._shownLimit <= 0;
    node.more.disabled = locked || this._shownLimit >= this._maxLimit;

    // L’intégration décide du franchissement. Un premier état déjà actif,
    // une interruption ou le retour du réseau ne constituent pas une montée.
    const alarm = linked && !this.preview && this.isConnected ? state("alerte_remplissage") : null;
    const trigger = this._lastAlarm === "off" && alarm === "on";
    this._lastAlarm = alarm;
    const reached = linked && state("alerte_remplissage") === "on";
    node.alarm.classList.toggle("reached", reached);
    const left = this._shownLimit != null && volume != null ? this._shownLimit - volume : null;
    write("alarmState", this._writing ? "Enregistrement…" : reached ? "Seuil atteint" :
      limit === 0 ? "Désactivée" : !linked ? "Hors ligne" :
      limit == null || missing(state("alerte_remplissage")) ? "Indisponible" :
      stale || left == null ? "En attente" :
      left > 0 ? "Encore " + fmt(left) + " L" : "Niveau déjà atteint");
    if (trigger && !this._starting) {
      try { this._chime(); }
      catch {
        this._closeAudio();
        this._feedback("Alerte atteinte. Le son local n’a pas pu être lu.");
      }
    }
    const audible = this._audio?.state === "running" && !this._starting;
    node.sound.disabled = !!this.preview || !!this._starting;
    node.sound.setAttribute("aria-pressed", String(audible));
    write("soundLabel", this._starting ? "Activation du son…" : audible ? "Son actif · Désactiver" :
      this._audio ? "Réactiver et tester le son" : "Activer et tester le son");

    let note = "", action = "";
    if (!obj("volume") || !obj("connexion")) {
      note = "Entité introuvable · " + (!obj("volume") ? this.ids.volume : this.ids.connexion);
    } else if (linked) {
      if (/passer en kg|unit[ée] inconnue/i.test(status)) {
        note = "La balance doit transmettre son poids en kg.";
        action = "mode_kg";
      } else if (/z[ée]ro/i.test(status)) {
        note = "Retirez le fût et attendez la stabilisation de la lecture.";
        action = "zero";
      } else if (/peser le f[ûu]t vide/i.test(status)) {
        note = "Posez le fût vide avec ses raccords et attendez la stabilisation.";
        action = "fut_vide";
      } else if (status && !["Prêt", "Fût retiré"].includes(status)) {
        note = status;
      } else if (level > 100 || (capacity > 0 && volume > capacity)) {
        note = "Volume supérieur à la capacité. Vérifiez la tare et la capacité du fût.";
      }
    }
    node.warning.hidden = !note;
    write("note", note);
    this.commands.forEach(b => {
      const key = b.dataset.command;
      if (node.warning.contains(b)) b.hidden = key !== action;
      b.disabled = !!this.preview || !!this._sending || !linked || !obj(key) ||
        state(key) === "unavailable" || (key !== "mode_kg" && raw == null) ||
        (["fut_vide", "etalonnage"].includes(key) && live("poids", "kg") == null) ||
        (key === "etalonnage" && num("reference", "kg") == null);
    });
  }
}

if (!customElements.get(tag)) {
  customElements.define(tag, PlaatoKegCard);
  window.customCards = window.customCards || [];
  window.customCards.push({type:tag, name:"PLAATO Keg Local", description:"Poids et volume du fût en direct", preview:true});
}
})();

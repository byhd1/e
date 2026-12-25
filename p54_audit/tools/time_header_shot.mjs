import { connect, sleep } from "../../p32_audit/tools/cdp_lib.mjs";
const c = await connect();
await c.viewport(1280, 900, false);
for (const [lang, name] of [["zh","zh"],["ru","ru"],["en","en"]]) {
  await c.nav("http://127.0.0.1:8765/index.html?lang=" + lang + "&_=" + Date.now());
  await c.waitReady(); await sleep(700);
  const t = await c.ev("document.getElementById('subLine').innerText");
  console.log(name, "|", t);
  if (lang === "zh") await c.shot("p12_audit/shots/p54_zh_time_header_1280.png");
  if (lang === "ru") await c.shot("p12_audit/shots/p54_ru_time_header_1280.png");
}
await c.viewport(390, 844, true);
await c.nav("http://127.0.0.1:8765/index.html?lang=zh&_=" + Date.now());
await c.waitReady(); await sleep(700);
console.log("390 zh |", await c.ev("document.getElementById('subLine').innerText"));
await c.shot("p12_audit/shots/p54_zh_time_header_390.png");
console.log("JS errors", c.errs.length);
await c.ws.close();
process.exit(0);


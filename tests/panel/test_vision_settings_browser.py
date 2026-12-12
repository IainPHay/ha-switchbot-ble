"""Offline Chromium regression for the dedicated Vision settings panel.

Run after npm run build: python3 tests/panel/test_vision_settings_browser.py
Requires system Chromium; never connects to Home Assistant or BLE.
"""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "custom_components/ha_switchbot_ble/frontend/switchbot-panel.js"
HTML = r"""<!doctype html><meta charset="utf-8"><body><pre id="result">NOT_RUN</pre>
<script type="module">
/* BUNDLE */
</script><script type="module">
const out = document.querySelector("#result");
const checks = [];
function check(value, label) {
  if (!value) throw Error(label);
  checks.push(label);
}
await customElements.whenDefined("sb-vision-settings");
const p = document.createElement("sb-vision-settings");
const states = {}, entities = {}, calls = [];
const dev = {device_id:"vision-device",entry_id:"test",name:"Test",model:"Keypad Vision",available:true,kind:"sensor",features:{}};
const add = (domain, key, value, attrs = {}, category = "diagnostic", platform = "ha_switchbot_ble") => {
  // Deliberately arbitrary IDs, to prove translation-key binding.
  const id = domain + ".renamed_" + Object.keys(entities).length;
  entities[id] = {entity_id:id,device_id:dev.device_id,platform,entity_category:category,translation_key:key};
  states[id] = {entity_id:id,state:value,attributes:attrs,last_changed:"",last_updated:""};
  return id;
};
const status = add("sensor","vision_settings_status","not_read");
const button = add("button","refresh_settings","unknown");
const trigger = add("sensor","vision_detection_trigger","unknown");
const voice = add("select","vision_voice_volume_control","unknown",{options:["mute","low","medium","high"]},"config");
const detect = add("select","vision_detection_trigger_control","unknown",{options:["auto","manual"]},"config");
add("sensor","vision_voice_volume","unknown");
add("sensor","vision_backlight_mode","unknown");
const fake = add("select","vision_signal_tone_volume_control","medium",{options:["low","medium"]},"config","other_integration");
const hass = {states,entities,language:"en",formatEntityState:(s,v)=>v??s.state,callService:async(d,s,data)=>{calls.push([d,s,data]);}};
p.device=dev;p.hass=hass;document.body.append(p);
const update=async()=>{p.hass={...hass};await p.updateComplete;};
const row=(key)=>p.shadowRoot.querySelector('[data-field="'+key+'"]');
const select=(key)=>row(key)?.querySelector("select");
try {
  await update();
  check(p.shadowRoot.querySelectorAll("[data-field]").length===9,"nine settings rows");
  check(calls.length===0,"no startup services");
  check(select("voice_volume").disabled && select("voice_volume").value==="","unknown volume disabled");
  check(select("detection_trigger").disabled,"unknown recognition disabled");
  check(!select("signal_tone_volume"),"foreign integration ignored");
  check(!select("voice_language"),"language read-only");
  check(!select("backlight_mode"),"backlight read-only");
  p.shadowRoot.querySelector('[data-act="vision-refresh"]').click();
  await update();
  check(calls.length===1&&calls[0][0]==="button"&&calls[0][1]==="press"&&calls[0][2].entity_id===button,"explicit refresh only");
  states[status].state="complete";states[trigger].state="auto";states[voice].state="mute";states[detect].state="auto";
  await update();
  check(!select("voice_volume").disabled&&select("voice_volume").value==="mute","verified volume enabled");
  check(!select("detection_trigger").disabled&&select("detection_trigger").value==="auto","verified recognition enabled");
  const v=select("voice_volume");v.value="low";v.dispatchEvent(new Event("change"));await update();
  check(calls.length===2&&calls[1][0]==="select"&&calls[1][1]==="select_option"&&calls[1][2].entity_id===voice&&calls[1][2].option==="low","one targeted select action");
  check(select("voice_volume").value==="mute","no optimistic state change");
  states[trigger].state="schedule";await update();
  check(select("detection_trigger").disabled,"schedule protected");
  states[status].state="partial";await update();
  check(select("voice_volume").disabled,"partial read blocks editing");
  states[status].state="complete";states[trigger].state="auto";p.device={...dev,model:"Keypad Vision Pro"};await update();
  check(!select("detection_trigger"),"Pro recognition read-only");
  check(!select("voice_volume").disabled,"Pro volume remains supported");
  p.hass={...hass,language:"pl"};await p.updateComplete;
  check(p.shadowRoot.textContent.includes("Rozpoznawanie twarzy"),"Polish translation");
  check(calls.length===2,"no hidden calls");
  const wsCalls = [];
  let reply = {counts:{pin:2,nfc:0,fingerprint:3,face:4}};
  let pending;
  const credentialHass = {...hass, callWS:async msg=>{
    wsCalls.push(msg);
    if (reply instanceof Error) throw reply;
    if (pending) return pending;
    return reply;
  }};
  const page = document.createElement("sb-device-page");
  page.device=dev;page.hass=credentialHass;page.section="credentials";document.body.append(page);
  await page.updateComplete;
  const inventory = ()=>page.shadowRoot.querySelector("sb-vision-credentials");
  const ready=async()=>{await page.updateComplete;await inventory().updateComplete;};
  const count=(kind)=>inventory().shadowRoot.querySelector('[data-kind="'+kind+'"] strong')?.textContent;
  const read=()=>inventory().shadowRoot.querySelector('[data-act="read-counts"]').click();
  await ready();
  check(!!inventory(),"Vision credential route");
  check(inventory().shadowRoot.querySelectorAll("[data-kind]").length===4,"standard has four credential kinds");
  check(count("face")==="—"&&wsCalls.length===0,"inventory unknown on startup; no services");
  read();await ready();
  check(wsCalls.length===1&&wsCalls[0].type==="ha_switchbot_ble/keypad/vision_counts"&&wsCalls[0].entry_id==="test","single explicit inventory call");
  check(count("nfc")==="0"&&count("face")==="4","zero preserved and counts shown");
  reply={counts:{pin:2,nfc:0,fingerprint:3}};
  read();await ready();
  check(count("face")==="—"&&count("pin")==="2"&&count("nfc")==="0","short Standard reply preserves known counts");
  check(inventory().shadowRoot.querySelector('[role="status"]').textContent.includes("Partial inventory"),"partial inventory explicitly labelled");
  reply={counts:{pin:2,nfc:0,fingerprint:3,face:null}};
  read();await ready();
  check(count("pin")==="—"&&!!inventory().shadowRoot.querySelector('[role="alert"]'),"null face rejected");
  reply={counts:{pin:2,nfc:255,fingerprint:3,face:4}};
  read();await ready();
  check(count("face")==="—"&&!!inventory().shadowRoot.querySelector('[role="alert"]'),"invalid response clears all counts");
  reply=new Error("Keypad busy");
  read();await ready();
  check(count("pin")==="—"&&inventory().shadowRoot.querySelector('[role="alert"]').textContent.includes("Keypad busy"),"failure visibly clears counts");
  reply={counts:{pin:2,nfc:0,fingerprint:3,face:4,palm:5}};
  page.device={...dev,model:"Keypad Vision Pro",entry_id:"pro",device_id:"pro-device"};
  await ready();
  check(count("face")==="—"&&inventory().shadowRoot.querySelectorAll("[data-kind]").length===5,"new device starts unknown; Pro palm supported");
  read();await ready();
  check(count("palm")==="5"&&wsCalls.at(-1).entry_id==="pro","Pro reads own inventory");
  reply={counts:{pin:2,nfc:0,fingerprint:3,palm:5}};
  read();await ready();
  check(count("pin")==="—"&&!!inventory().shadowRoot.querySelector('[role="alert"]'),"Pro missing face rejected");
  reply={counts:{pin:2,nfc:0,fingerprint:3,face:4,palm:5}};
  let release;
  pending=new Promise(resolve=>{release=resolve;});
  read();await ready();
  check(inventory().shadowRoot.querySelector('[data-act="read-counts"]').disabled,"read disables repeated actions");
  page.device={...dev,entry_id:"another",device_id:"another-device"};await ready();
  release(reply);await ready();pending=undefined;
  check(count("face")==="—","inflight old-device result isolated");
  page.section="settings";await page.updateComplete;
  check(!!page.shadowRoot.querySelector("sb-vision-settings"),"settings tab remains available");
  page.device={...dev,model:"keypad",kind:"keypad",entry_id:"legacy",features:{keypad:true}};page.section="credentials";await page.updateComplete;
  check(!page.shadowRoot.querySelector("sb-vision-credentials"),"legacy keypads do not get experimental tab");
  // Activity is a direct, manual keypad snapshot, not recorder history.
  const activityCalls = [];
  const validRow = {timestamp:1797074400,sequence:1,source:"face",type:"unlocked",source_code:6,action_code:0};
  let activityReply = {records:[validRow],end_reached:true};
  let activityPending;
  page.hass={...hass,callWS:async msg=>{
    activityCalls.push(msg);
    if(activityPending) return activityPending;
    if(activityReply instanceof Error) throw activityReply;
    return activityReply;
  }};
  page.device=dev;page.section="activity";
  const activity=()=>page.shadowRoot.querySelector("sb-vision-activity");
  const activityReady=async()=>{await page.updateComplete;await activity().updateComplete;};
  const clickHistory=()=>activity().shadowRoot.querySelector('[data-act="read-history"]').click();
  const activityText=()=>activity().shadowRoot.textContent;
  const rows=()=>activity().shadowRoot.querySelectorAll(".record");
  await activityReady();
  check(!!activity()&&activityCalls.length===0&&rows().length===0,"Activity route never reads automatically");
  check(activityText().includes("Interpretation is unverified"),"Activity uncertainty explicit");
  clickHistory();await activityReady();
  check(activityCalls.length===1&&activityCalls[0].type==="ha_switchbot_ble/keypad/vision_history"&&activityCalls[0].entry_id==="test","single manual history request");
  check(rows().length===1&&activityText().includes("Reported unlock")&&activityText().includes("Face")&&activityText().includes("UTC"),"face event is labelled unverified and timestamped");
  check(activityText().includes("Sequence 1")&&activityText().includes("Source 6")&&activityText().includes("Action 0"),"bounded diagnostic codes visible");
  activityReply={records:[{...validRow,source:"unknown",type:"unknown",source_code:99}],end_reached:true};
  clickHistory();await activityReady();
  check(activityText().includes("Unknown event")&&activityText().includes("Unknown source"),"unknown codes not inferred");
  activityReply={records:[],end_reached:true};clickHistory();await activityReady();
  check(rows().length===0&&activityText().includes("returned no records"),"empty response distinguished from not read");
  activityReply={records:Array.from({length:10},(_,i)=>({...validRow,sequence:i})),end_reached:false};
  clickHistory();await activityReady();
  check(rows().length===10&&activityText().includes("older records may exist"),"bounded snapshot labelled");
  for(const malformed of [
    {records:[validRow,validRow],end_reached:true},
    {records:[{...validRow,timestamp:0}],end_reached:true},
    {records:[{...validRow,source_code:256}],end_reached:true},
    {records:[{...validRow,type:"invented"}],end_reached:true},
    {records:[validRow],end_reached:false},
    {records:Array(11).fill(validRow),end_reached:true},
    null
  ]){
    activityReply=malformed;clickHistory();await activityReady();
    check(rows().length===0&&activityText().includes("Invalid history response"),"malformed history rejected");
  }
  activityReply=new Error("Keypad busy");clickHistory();await activityReady();
  check(rows().length===0&&activityText().includes("Keypad busy"),"history error clears stale results");
  let finish;
  activityPending=new Promise(resolve=>{finish=resolve;});
  clickHistory();await activityReady();
  const n=activityCalls.length;
  clickHistory();await activityReady();
  check(activityCalls.length===n&&activity().shadowRoot.querySelector('[data-act="read-history"]').disabled,"busy history suppresses repeated reads");
  page.device={...dev,entry_id:"new-vision",device_id:"new-vision"};await activityReady();
  finish({records:[validRow],end_reached:true});await activityReady();activityPending=undefined;
  check(rows().length===0&&activityText().includes("No history retrieved"),"history result isolated across devices");
  page.device={...dev,available:false};await activityReady();
  check(activity().shadowRoot.querySelector('[data-act="read-history"]').disabled,"unavailable device cannot read");
  page.device={...dev,model:"keypad",kind:"keypad",entry_id:"legacy",features:{keypad:true}};await page.updateComplete;
  check(!activity(),"legacy keypad cannot access experimental activity");
  page.device={...dev,model:"Keypad Vision Pro",entry_id:"pro",device_id:"pro"};await activityReady();
  check(!!activity(),"Pro research route supported");
  page.hass={...page.hass,language:"pl"};await activityReady();
  check(activityText().includes("Aktywność klawiatury"),"Activity Polish translation");
  page.hass={...page.hass,language:"en"};await activityReady();
  activityReply={records:[{...validRow,credential_id:123,raw:"secret-test-marker"}],end_reached:true};
  clickHistory();await activityReady();
  check(!activityText().includes("secret-test-marker")&&!activityText().includes("#123"),"unexpected private fields not rendered");
  out.textContent="PASS: "+checks.join(" | ");
} catch (err) {out.textContent="FAIL: "+err.message+" | "+checks.join(" | ");}
</script>"""
def main():
    with tempfile.TemporaryDirectory(prefix="vision-panel-") as temp:
        path = Path(temp) / "test.html"
        path.write_text(HTML.replace("/* BUNDLE */", BUNDLE.read_text().replace("</script", r"<\/script")), encoding="utf-8")
        result = subprocess.run(
            ["chromium", "--headless", "--disable-gpu", "--no-first-run",
             "--disable-background-networking", "--no-default-browser-check",
             f"--user-data-dir={temp}/profile", "--virtual-time-budget=3000",
             "--dump-dom", path.as_uri()],
            capture_output=True, text=True, timeout=40, check=True,
        )
        line = result.stdout.split('<pre id="result">', 1)[1].split("</pre>", 1)[0]
        print(line)
        if not line.startswith("PASS:"):
            raise SystemExit(1)

if __name__ == "__main__":
    main()

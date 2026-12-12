import { css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import { mdiRefresh, mdiInformationOutline, mdiFaceRecognition, mdiVolumeHigh, mdiLightbulbOutline } from "@mdi/js";

import { SbElement, errorMessage, safeElement } from "../../base";
import { batteryLevel, deviceEntities, formatState } from "../../devices";
import { sharedStyles } from "../../styles";
import type { SwitchbotDevice } from "../../types";
import { VISION_FIELDS, canChange, known, supportsControl, visionEntity, type VisionField } from "./vision-settings";
import "../sb-icon";

@safeElement("sb-vision-settings")
export class SbVisionSettings extends SbElement {
  @property({ attribute: false }) device!: SwitchbotDevice;
  @state() private _busy: "read" | "write" | null = null;
  @state() private _error?: string;

  private get _entities() { return deviceEntities(this.hass, this.device); }
  private get _status() { return visionEntity(this._entities, "sensor", "vision_settings_status"); }
  private get _reading() { return this._busy === "read" || this._status?.state?.state === "reading"; }
  private get _blocked() { return !!this._busy || this._reading; }

  private async _refresh() {
    const button = visionEntity(this._entities, "button", "refresh_settings");
    if (this._blocked || !button?.state || button.state.attributes.restored || button.state.state === "unavailable") return;
    await this._call("button", "press", button.entity_id);
  }
  private async _change(field: VisionField, option: string) {
    if (this._blocked || !canChange(this.device, field, this._entities)) return;
    const control = visionEntity(this._entities, "select", "vision_" + field.key + "_control")!;
    if (option === control.state!.state || !control.state!.attributes.options.includes(option)) return;
    await this._call("select", "select_option", control.entity_id, { option });
  }
  private async _call(domain: string, service: string, id: string, data: Record<string, unknown> = {}) {
    this._busy = domain === "button" ? "read" : "write";
    this._error = undefined;
    try {
      await this.hass.callService(domain, service, { entity_id: id, ...data });
    } catch (err) {
      this._error = errorMessage(err);
    } finally {
      this._busy = null;
    }
  }

  protected override render() {
    const entities = this._entities;
    const status = this._status?.state?.state;
    const refresh = visionEntity(entities, "button", "refresh_settings");
    const attempt = visionEntity(entities, "sensor", "vision_settings_last_attempt");
    const battery = batteryLevel(this.hass, this.device);
    const firmware = entities.find(e => e.platform === "ha_switchbot_ble" && e.domain === "sensor" && e.translation_key === "firmware");
    const message = this._busy === "write" ? "writing" : this._reading ? "reading" : status === "complete" ? "complete" : status === "not_read" ? "not_read" :
      !status || status === "unavailable" || status === "unknown" ? "unavailable" : "incomplete";
    return html`
      <section class="card summary">
        <div class="card-header"><div>${this.device.model_name ?? this.device.model}</div><span class="spacer"></span>
          <button class="btn outlined" data-act="vision-refresh" ?disabled=${this._blocked || !refresh?.state || refresh.state.attributes.restored || refresh.state.state === "unavailable"} @click=${this._refresh}>
            <sb-icon .path=${mdiRefresh} .size=${18}></sb-icon>${this.t("vision.refresh")}
          </button>
        </div>
        <div class="card-content">
          <div class="chips">
            ${battery !== null ? html`<span class="chip">${this.t("vision.battery")} ${battery}%</span>` : nothing}
            ${known(firmware) ? html`<span class="chip">${this.t("vision.firmware")} ${formatState(this.hass, firmware?.state)}</span>` : nothing}
            <span class="chip" data-status=${status ?? "missing"}>${formatState(this.hass, this._status?.state)}</span>
          </div>
          <p class="intro" role="status">${this.t(`vision.${message}`)}</p>
          ${known(attempt) ? html`<p class="intro">${this.t("vision.last_attempt")}: ${formatState(this.hass, attempt?.state)}</p>` : nothing}
          ${this._error ? html`<p class="error-text" role="alert">${this._error}</p>` : nothing}
        </div>
      </section>
      <div class="groups">
        ${this._group("recognition", mdiFaceRecognition)}
        ${this._group("sound", mdiVolumeHigh)}
        ${this._group("backlight", mdiLightbulbOutline)}
      </div>
      <p class="intro"><sb-icon .path=${mdiInformationOutline} .size=${16}></sb-icon> ${this.t("vision.note")}</p>`;
  }
  private _group(group: VisionField["group"], icon: string) {
    return html`<section class="card" data-group=${group}>
      <h2 class="card-header"><sb-icon .path=${icon}></sb-icon>${this.t(`vision.${group}`)}</h2>
      <div class="list">${VISION_FIELDS.filter(f => f.group === group).map(f => this._field(f))}</div>
    </section>`;
  }
  private _field(field: VisionField) {
    const entities = this._entities;
    const sensor = visionEntity(entities, field.domain, "vision_" + field.key);
    const control = visionEntity(entities, "select", "vision_" + field.key + "_control");
    const writable = supportsControl(this.device, field);
    const scheduled = field.group === "recognition" && visionEntity(entities, "sensor", "vision_detection_trigger")?.state?.state === "schedule";
    const enabled = writable && !!control?.state && !control.state.attributes.restored;
    const options: string[] = Array.isArray(control?.state?.attributes.options) ? control!.state!.attributes.options : [];
    const current = control?.state?.state;
    const valid = known(control) && options.includes(current!);
    const label = this.t(`vision.fields.${field.key}`);
    const value = sensor?.state ? formatState(this.hass, sensor.state) :
      valid ? formatState(this.hass, control?.state) : this.t("vision.not_exposed");
    return html`<div class="item" data-field=${field.key}>
      <div class="text"><span class="headline">${label}</span>
        <span class="supporting">${!writable ? this.t("vision.read_only") : !enabled ? this.t("vision.enable_control") :
          scheduled ? this.t("vision.schedule_active") : !canChange(this.device, field, entities) ? this.t("vision.refresh_required") : nothing}</span></div>
      ${enabled ? html`<select aria-label=${label} .value=${valid ? current! : ""} ?disabled=${this._blocked || !canChange(this.device, field, entities)}
        @change=${(ev: Event) => { const el = ev.target as HTMLSelectElement; const option = el.value; el.value = valid ? current! : ""; void this._change(field, option); }}>
        ${!valid ? html`<option value="" disabled selected>${value}</option>` : nothing}
        ${options.map(o => html`<option value=${o} ?selected=${o === current}>${this.hass.formatEntityState?.(control!.state!, o) ?? o}</option>`)}
      </select>` : html`<span class="secondary value">${value}</span>`}
    </div>`;
  }
  static override styles = [sharedStyles, css`
    :host { display: flex; flex-direction: column; gap: 16px; }
    .groups { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 310px), 1fr)); gap: 16px; align-items: start; }
    h2.card-header { margin: 0; font-size: 16px; font-weight: 500; }
    .intro { margin-top: 8px; }
    .item { gap: 10px; }
    .item .headline { overflow-wrap: anywhere; }
    .item .supporting:empty { display: none; }
    select, .value { max-width: 48%; min-width: 0; text-align: end; }
    .summary .card-header { flex-wrap: wrap; }
    @media (max-width: 600px) { :host, .groups { gap: 8px; } }
  `];
}
declare global { interface HTMLElementTagNameMap { "sb-vision-settings": SbVisionSettings; } }

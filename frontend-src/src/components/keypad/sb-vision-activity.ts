import { css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import { mdiHistory, mdiRefresh } from "@mdi/js";
import { WS } from "../../api";
import { SbElement, errorMessage, safeElement } from "../../base";
import { locale, type StringKey } from "../../localize";
import { sharedStyles } from "../../styles";
import type { SwitchbotDevice } from "../../types";
import "../sb-icon";

const SOURCES = ["passcode", "nfc", "fingerprint", "lock_button", "alarm", "face", "doorbell", "palm_vein", "unknown"];
const TYPES = ["unlocked", "unlock_failed", "verification_failed", "expired_credential", "locked", "lock_failed", "low_battery", "locked_out", "tamper", "doorbell", "doorbell_scene", "unknown"];
type RecordRow = { timestamp: number; sequence: number; source: string; type: string; source_code: number; action_code: number };
type Snapshot = { records: RecordRow[]; end_reached: boolean };

function integer(value: unknown, min: number, max: number): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= min && value <= max;
}
function decode(value: unknown): Snapshot | undefined {
  if (!value || typeof value !== "object") return;
  const { records, end_reached } = value as Partial<Snapshot>;
  if (!Array.isArray(records) || records.length > 10 || typeof end_reached !== "boolean" ||
      (!end_reached && records.length !== 10)) return;
  const seen = new Set<string>();
  const clean: RecordRow[] = [];
  for (const row of records) {
    if (!row || typeof row !== "object" ||
        !integer(row.timestamp, 1, 0xffffffff) || !integer(row.sequence, 0, 255) ||
        !integer(row.source_code, 0, 255) || !integer(row.action_code, 0, 255) ||
        !SOURCES.includes(row.source) || !TYPES.includes(row.type)) return;
    const key = row.timestamp + ":" + row.sequence;
    if (seen.has(key)) return;
    seen.add(key);
    const { timestamp, sequence, source, type, source_code, action_code } = row;
    clean.push({ timestamp, sequence, source, type, source_code, action_code });
  }
  return { records: clean, end_reached };
}

/** Manual experimental snapshot only. No polling, local storage or identity inference. */
@safeElement("sb-vision-activity")
export class SbVisionActivity extends SbElement {
  @property({ attribute: false }) device!: SwitchbotDevice;
  @state() private _snapshot?: Snapshot;
  @state() private _busy = false;
  @state() private _error?: string;

  private async _read() {
    if (this._busy || !this.device.available) return;
    const entryId = this.device.entry_id;
    this._snapshot = undefined;
    this._error = undefined;
    this._busy = true;
    try {
      const response = await this.hass.callWS<unknown>({
        type: WS + "/keypad/vision_history", entry_id: entryId,
      });
      if (!this.isConnected || this.device.entry_id !== entryId) return;
      const snapshot = decode(response);
      if (!snapshot) throw new Error(this.t("vision_activity.invalid"));
      this._snapshot = snapshot;
    } catch (err) {
      if (this.isConnected && this.device.entry_id === entryId) this._error = errorMessage(err);
    } finally {
      this._busy = false;
    }
  }

  private _row(row: RecordRow) {
    const timestamp = new Date(row.timestamp * 1000).toLocaleString(locale(this.hass), {
      dateStyle: "medium", timeStyle: "medium", timeZone: "UTC",
    });
    return html`<div class="record" data-event=${row.type}>
      <div class="record-main">
        <strong>${this.t(("vision_activity.events." + row.type) as StringKey)}</strong>
        <span>${this.t(("vision_activity.sources." + row.source) as StringKey)}</span>
      </div>
      <div class="secondary details"><time datetime=${new Date(row.timestamp * 1000).toISOString()}>${timestamp} UTC</time>
        <span>${this.t("vision_activity.codes", { sequence: row.sequence, source: row.source_code, action: row.action_code })}</span>
      </div>
    </div>`;
  }

  protected override render() {
    const snapshot = this._snapshot;
    return html`<section class="card">
      <div class="card-header">
        <sb-icon .path=${mdiHistory}></sb-icon>${this.t("vision_activity.title")}<span class="spacer"></span>
        <button class="btn outlined" data-act="read-history" ?disabled=${this._busy || !this.device.available} @click=${this._read}>
          <sb-icon .path=${mdiRefresh} .size=${18}></sb-icon>${this.t("vision_activity.read")}
        </button>
      </div>
      <div class="card-content">
        <p class="intro">${this.t("vision_activity.experimental")}</p>
        <p class="intro">${this.t("vision_activity.disclaimer")}</p>
        <p class="intro status" role="status">${this._busy ? this.t("vision_activity.reading") :
          this._error ? this.t("vision_activity.failed") :
          !snapshot ? this.t("vision_activity.not_read") :
          !snapshot.records.length ? this.t("vision_activity.empty") :
          this.t(snapshot.end_reached ? "vision_activity.end" : "vision_activity.limit", { n: snapshot.records.length })}</p>
        ${this._error ? html`<p class="error-text" role="alert">${this._error}</p>` : nothing}
      </div>
      ${snapshot?.records.length ? html`<div class="records">${snapshot.records.map(row => this._row(row))}</div>` : nothing}
    </section>`;
  }

  static override styles = [sharedStyles, css`
    :host { display: block; min-width: 0; }
    .card-header { flex-wrap: wrap; }
    .intro + .intro { margin-top: 8px; }
    .status { font-weight: 500; }
    .error-text { overflow-wrap: anywhere; }
    .records { border-top: 1px solid var(--divider-color); }
    .record { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 16px; flex-wrap: wrap; }
    .record + .record { border-top: 1px solid var(--divider-color); }
    .record-main, .details { display: flex; flex-direction: column; gap: 4px; min-width: 0; overflow-wrap: anywhere; font-size: 14px; }
    .record-main strong { font-size: 16px; font-weight: 500; }
    @media(max-width: 600px) { .record { align-items: flex-start; flex-direction: column; gap: 6px; } }
  `];
}
declare global { interface HTMLElementTagNameMap { "sb-vision-activity": SbVisionActivity; } }

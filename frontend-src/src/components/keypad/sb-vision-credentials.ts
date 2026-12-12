import { css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import { mdiAccountMultipleOutline, mdiRefresh, mdiInformationOutline } from "@mdi/js";
import { WS } from "../../api";
import { SbElement, errorMessage, safeElement } from "../../base";
import { sharedStyles } from "../../styles";
import type { SwitchbotDevice } from "../../types";
import { isStandardVision } from "./vision-settings";
import "../sb-icon";

type Kind = "pin" | "nfc" | "fingerprint" | "face" | "palm";

/** Inventory is a momentary count snapshot, not a list of people or slots. */
@safeElement("sb-vision-credentials")
export class SbVisionCredentials extends SbElement {
  @property({ attribute: false }) device!: SwitchbotDevice;
  @state() private _counts?: Partial<Record<Kind, number>>;
  @state() private _busy = false;
  @state() private _error?: string;

  private get _kinds(): Kind[] {
    return isStandardVision(this.device) ? ["face", "fingerprint", "pin", "nfc"] : ["face", "fingerprint", "palm", "pin", "nfc"];
  }
  private async _read() {
    if (this._busy) return;
    const entryId = this.device.entry_id;
    const kinds = this._kinds;
    const standard = isStandardVision(this.device);
    this._counts = undefined;
    this._error = undefined;
    this._busy = true;
    try {
      const response = await this.hass.callWS<{counts: Record<string, unknown>}>({
        type: WS + "/keypad/vision_counts", entry_id: entryId,
      });
      if (this.device.entry_id !== entryId) return;
      const counts: Partial<Record<Kind, number>> = {};
      for (const kind of kinds) {
        const value = response.counts?.[kind];
        // Standard Vision can return only the common six-byte prefix.
        // Only an absent face count is permitted; null and malformed values
        // remain invalid, as do missing required counters on either model.
        if (standard && kind === "face" && value === undefined) continue;
        if (typeof value !== "number" || !Number.isInteger(value) || value < 0 || value > 100) {
          throw new Error(this.t("vision_inventory.invalid"));
        }
        counts[kind] = value;
      }
      this._counts = counts;
    } catch (err) {
      if (this.device.entry_id === entryId) this._error = errorMessage(err);
    } finally {
      this._busy = false;
    }
  }
  protected override render() {
    return html`
      <section class="card">
        <div class="card-header"><sb-icon .path=${mdiAccountMultipleOutline}></sb-icon>
          ${this.t("vision_inventory.title")}<span class="spacer"></span>
          <button class="btn outlined" data-act="read-counts" ?disabled=${this._busy} @click=${this._read}>
            <sb-icon .path=${mdiRefresh} .size=${18}></sb-icon>${this.t("vision_inventory.read")}
          </button>
        </div>
        <div class="card-content">
          <p class="intro">${this.t("vision_inventory.experimental")}</p>
          <p class="intro" role="status">${this.t(this._busy ? "vision_inventory.reading" :
            this._counts ? (this._counts.face === undefined ? "vision_inventory.partial" : "vision_inventory.complete") : "vision_inventory.not_read")}</p>
          ${this._error ? html`<p class="error-text" role="alert">${this._error}</p>` : nothing}
          <div class="counts">
            ${this._kinds.map(kind => html`<div class="count" data-kind=${kind}>
              <span class="secondary">${this.t(`vision_inventory.kinds.${kind}`)}</span>
              <strong>${this._counts?.[kind] ?? "—"}</strong>
              ${this._counts && this._counts[kind] === undefined ? html`<span class="secondary">${this.t("vision_inventory.not_reported")}</span>` : nothing}
            </div>`)}
          </div>
        </div>
      </section>
      <section class="card"><div class="card-header">${this.t("vision_inventory.people")}</div>
        <div class="card-content">
          <p class="intro">${this.t("vision_inventory.no_names")}</p>
          <p class="intro"><sb-icon .path=${mdiInformationOutline} .size=${16}></sb-icon> ${this.t("vision_inventory.next")}</p>
        </div>
      </section>`;
  }
  static override styles = [sharedStyles, css`
    :host { display:flex; flex-direction:column; gap:16px; }
    .card-header { flex-wrap:wrap; }
    .counts { display:grid; grid-template-columns:repeat(auto-fit,minmax(100px,1fr)); gap:12px; margin-top:16px; }
    .count { display:flex; flex-direction:column; gap:8px; padding:12px; border:1px solid var(--divider-color); border-radius:8px; }
    .count strong { font-size:24px; font-weight:500; }
    p.intro + p.intro { margin-top:8px; }
    @media(max-width:600px) { :host { gap:8px; } .counts { grid-template-columns:repeat(2,minmax(0,1fr)); } }
  `];
}
declare global { interface HTMLElementTagNameMap { "sb-vision-credentials": SbVisionCredentials; } }

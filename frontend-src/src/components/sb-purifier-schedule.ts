import { css, html, nothing } from "lit";
import { property, state } from "lit/decorators.js";
import { mdiRefresh } from "@mdi/js";

import { purifierSchedules } from "../api";
import { SbElement, errorMessage, safeElement } from "../base";
import { localizeList } from "../localize";
import { sharedStyles } from "../styles";
import type { PurifierSchedule, SwitchbotDevice } from "../types";
import { hhmm } from "./schedule-time";
import "./sb-icon";

@safeElement("sb-purifier-schedule")
export class SbPurifierSchedule extends SbElement {
  @property({ attribute: false }) device!: SwitchbotDevice;
  @state() private _items?: PurifierSchedule[];
  @state() private _busy = false;
  @state() private _error?: string;

  protected override firstUpdated(): void {
    void this._load();
  }

  private async _load(): Promise<void> {
    this._busy = true;
    this._error = undefined;
    try {
      this._items = await purifierSchedules(this.hass, this.device.entry_id);
    } catch (err) {
      this._error = errorMessage(err);
    } finally {
      this._busy = false;
    }
  }

  private _mode(p: PurifierSchedule): string {
    switch (p.mode) {
      case 1: return `${this.t("purifier_schedule.manual")} ${p.speed}%`;
      case 2: return this.t("purifier_schedule.auto");
      case 3: return this.t("purifier_schedule.sleep");
      case 4: return this.t("purifier_schedule.pet");
      default: return `${this.t("purifier_schedule.unknown")} (${p.mode})`;
    }
  }

  protected override render() {
    const days = localizeList(this.hass, "keypad.weekdays");
    return html`<section class="card">
      <div class="card-content intro">
        <div class="text"><div class="headline">${this.t("purifier_schedule.title")}</div>
          <div class="supporting">${this.t("purifier_schedule.explain")}</div></div>
        <button class="icon-btn" data-act="purifier-read" ?disabled=${this._busy}
          title=${this.t("common.reload")} aria-label=${this.t("common.reload")}
          @click=${() => this._load()}><sb-icon .path=${mdiRefresh}></sb-icon></button>
      </div>
      ${this._error ? html`<div class="card-content error-text">${this._error}</div>` : nothing}
      ${this._items === undefined && this._busy ? html`<div class="card-content busy"><span class="spinner"></span>${this.t("common.loading")}</div>` : nothing}
      ${this._items?.length === 0 ? html`<div class="card-content secondary">${this.t("purifier_schedule.empty")}</div>` : nothing}
      <div class="list">${this._items?.map((p) => html`<div class="item" data-schedule>
        <div class="text"><div>${hhmm(p.start)} · ${this.t(p.power ? "purifier_schedule.on" : "purifier_schedule.off")}</div>
          <div class="supporting">${p.days.length ? p.days.map((d) => days[d]).join(", ") : this.t("purifier_schedule.unknown_repeat")} ·
            ${this.t(p.enabled ? "keypad.schedule.enabled" : "purifier_schedule.disabled")}
            ${p.power ? html` · ${this._mode(p)}` : nothing}</div>
        </div>
      </div>`)}</div>
    </section>`;
  }

  static override styles = [sharedStyles, css`
    .intro { display: flex; align-items: flex-start; gap: 12px; }
    .intro .text { flex: 1; }
  `];
}

declare global {
  interface HTMLElementTagNameMap {
    "sb-purifier-schedule": SbPurifierSchedule;
  }
}

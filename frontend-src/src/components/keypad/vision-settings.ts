import type { DeviceEntity } from "../../devices";
import type { SwitchbotDevice } from "../../types";

/** Use the model and stable registry translation keys, not translated names or entity IDs. */
export function isVision(device: SwitchbotDevice): boolean {
  return ["keypad_vision", "keypad_vision_pro"].includes(device.model.toLowerCase().replace(/ /g, "_"));
}
export function isStandardVision(device: SwitchbotDevice): boolean {
  return device.model.toLowerCase().replace(/ /g, "_") === "keypad_vision";
}

export const VISION_FIELDS = [
  { key: "detection_sensitivity", group: "recognition", domain: "sensor", control: true },
  { key: "detection_trigger", group: "recognition", domain: "sensor", control: true },
  { key: "deactivation_interval", group: "recognition", domain: "sensor", control: true },
  { key: "voice_volume", group: "sound", domain: "sensor", control: true },
  { key: "signal_tone_volume", group: "sound", domain: "sensor", control: true },
  { key: "voice_language", group: "sound", domain: "sensor", control: false },
  { key: "key_tone", group: "sound", domain: "binary_sensor", control: false },
  { key: "backlight_mode", group: "backlight", domain: "sensor", control: false },
  { key: "backlight_level", group: "backlight", domain: "sensor", control: false },
] as const;
export type VisionField = typeof VISION_FIELDS[number];

export function visionEntity(entities: DeviceEntity[], domain: string, key: string): DeviceEntity | undefined {
  const matches = entities.filter(e => e.domain === domain && e.translation_key === key &&
    e.platform === "ha_switchbot_ble" && e.category === (domain === "select" ? "config" : "diagnostic"));
  return matches.length === 1 ? matches[0] : undefined;
}

export function isVisionSettingsEntity(e: DeviceEntity): boolean {
  if (e.platform !== "ha_switchbot_ble") return false;
  const key = e.translation_key;
  return (e.category === "diagnostic" && e.domain === "button" && key === "refresh_settings") ||
    (e.category === "diagnostic" && e.domain === "sensor" &&
      ["vision_settings_status", "vision_settings_last_attempt"].includes(key ?? "")) ||
    VISION_FIELDS.some(f =>
      (e.domain === f.domain && e.category === "diagnostic" && key === "vision_" + f.key) ||
      (f.control && e.domain === "select" && e.category === "config" && key === "vision_" + f.key + "_control"));
}

export function known(e?: DeviceEntity): boolean {
  return !!e?.state && !e.state.attributes.restored && !["unknown", "unavailable", ""].includes(e.state.state);
}
export function supportsControl(device: SwitchbotDevice, field: VisionField): boolean {
  return field.control && (field.group !== "recognition" || isStandardVision(device));
}
export function canChange(device: SwitchbotDevice, field: VisionField, entities: DeviceEntity[]): boolean {
  const control = visionEntity(entities, "select", "vision_" + field.key + "_control");
  const status = visionEntity(entities, "sensor", "vision_settings_status");
  const trigger = visionEntity(entities, "sensor", "vision_detection_trigger");
  const options = control?.state?.attributes.options;
  return supportsControl(device, field) && known(status) && status?.state?.state === "complete" &&
    (field.group !== "recognition" || (known(trigger) && ["auto", "manual"].includes(trigger!.state!.state))) &&
    known(control) && Array.isArray(options) && options.includes(control!.state!.state);
}

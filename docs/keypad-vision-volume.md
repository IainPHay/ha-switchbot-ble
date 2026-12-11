# Vision volume controls — B1 research prototype

This branch is stacked on the tested Stage 1 commit
5c6e850647a8536abac39ce3fc3330ad7c67726a (upstream PR #7, not merged when
this work began). Do not add commits to the Stage 1 PR branch.

## Evidence and scope

Aggro600/SwitchBot-Keypad-Manager (MIT) documents targeted voice and
signal-tone volume writes in docs/PROTOCOL.md and keypad_settings.py;
the author reports Vision Pro write/readback/restore testing. File blobs
e16e74f8d41b17f81c40d266ba125a65ff951c7c and
5641cf7dbb2c5860d0b0dc765ee6478edb76abf9 were reviewed. See
keypad-vision-settings.md for the retained MIT notice.
The reference uses status 01 and rereads all settings after a write.
Our prototype reads only the volume register, not credential or unrelated
settings data. Do not infer that a successful acknowledgment proves the
change was applied.

The standard Vision (owner-reported V28.48) returned the same successful
volume response in three Stage 1 reads: voice mute and signal tone medium.
Both matched the official app. No standard Vision write has been verified.
pySwitchbot keypad_vision.py and official SwitchBotAPI-BLE keypad.md
provide no independent targeted volume write implementation. The physical
app confirms features, not write byte layout. No evidence supports changes
to alarms, lock behaviour, detection settings, credentials or schedules
in this stage.

## Design

A single explicit, bounded exclusive encrypted connection, using the
Stage 1 ownership/cleanup contract, must encompass pre-read, at most one
targeted write, and readback of both channels. An already-correct value
requires only the pre-read. Unknown values and invalid pre-read responses
prevent writes. An uncertain write outcome must not be retried blindly.
Verify both the requested value and the unchanged companion channel.
No automatic rollback; an explicit fresh observation and separate
supervised restoration are required if the outcome is uncertain.
The prototype helper is not called by any live integration path.
No service, button, select, automatic polling or production deployment
is added at this point. The timeout covers the exchanges, not cleanup;
the caller must not report success if cleanup fails. Backend retries
during connection establishment are distinct from command retries.

## Next evidence gate

Use the official app first to change voice from mute to low while leaving
signal tone medium, then read both via the already installed Stage 1
reader. Restore via the app and repeat. If independent tone mapping is
needed, test a reversible tone change separately. These are controlled
readback observations, not proof of the write command.
Before an integration-originated write, wire the helper into an
explicit model-scoped workflow and test encrypted transport, contention,
cancellation, cleanup and HA state publication. Keep new controls opt-in
until hardware confirmation, and preserve the existing sensor IDs.
Avoid automatic changes or writes to accessibility/safety-related sound
behaviour; confirm official app and normal door operation after trials.

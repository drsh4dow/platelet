# Saving favor-games

[Session contract](../src/shared/settings/preferences.blood) · [Owner](../src/compositor/platelet/preference_owner.blood) · [File transaction](../src/compositor/platelet/preferences.blood)

Call `settings.Preferences.save` on the session event loop. Provide the last observed explicit value of `favor-games`, or `.None` for an absent key. An accepted request has a revision. There is room for one change to the shared file. Cancel before dispatch or wait for the result. Read `snapshot()` on reconnect; replaying a pending request risks a second write.

- **Attempted** advances on admission. A full slot or absent worker refuses admission.
- **Saved** advances only after reading back the expected bytes and checking the displaced file. The candidate has already passed the settings reader and differs in effective settings only at the requested field.
- **Applied** is Core's reported settings version. External changes can advance it independently. A saved file may still be awaiting the watcher's quiet period or Core's decision.

The writer requires an existing ordinary file and atomic exchange. It creates a private sibling named `platelet.toml.recovery` exclusively. After exchange that name holds the displaced entry. On uncertainty, stop and compare both paths before choosing the live contents and moving the recovery file aside. A late editor replacement can leave the candidate live and the editor version at the recovery path. No automatic rollback or retry. A crash before exchange can leave a partial candidate at the recovery path.

## Evidence and limits

- [Parser cases](../src/shared/settings/preferences_tests.blood) compare exact bytes for quoted names, comments, BOM and CRLF, distinguish removal from an explicit value and reject invalid settings.
- [Contract cases](../src/compositor/platelet/preferences_tests.blood) run the same cancellation, capacity, stale reply, merge and conflict sequence on memory and host filesystems. A controlled editor replaces the target after the final check. The test checks the editor bytes after a second attempted save.
- The live worker case uses a temporary file, a real writer and watcher and a separate unserviced order line. The test receiver reports adoption. Rebinding the subscriber models shell replacement. These checks do not exercise a graphical client, kill a shell process or measure display deadlines.

The session service is ready for callers. This slice covers one existing TOML file, one field and one latest outcome. It does not create missing files, preserve filesystem metadata, guarantee directory durability on power loss or protect against an editor writing through an old descriptor after verification. Draft reconciliation and UI belong to [#177](https://github.com/drsh4dow/platelet/issues/177).

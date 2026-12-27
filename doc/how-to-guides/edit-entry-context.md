# Entry descriptions and comments

An entry's English description and editing notes appear above its translations,
between the parent/child lists and synonyms. Read these notes before editing an
entry: they can explain its meaning or which children belong in the category.

The context displays nonempty `description:en`, `comment:en`, and `comments:en`
properties. These remain ordinary taxonomy properties. Use **Edit in properties**
to jump to the existing Properties table, then edit the appropriate value and
save your changes. Updating or removing a property also updates the context.

Imported entries show their context without the edit link, preserving their
existing read-only property behavior. Entries without these properties have no
context section.

## Change the main language

Select **Show all existing translations**, then **Make main language** beside
the translation you want to use. If the language has no translation yet, use
**Show another language** and add one first. Switching away from English
(`en`) or fallback translations (`xx`) requires confirmation.

Choose **Save Changes** to update the entry ID. It uses the new language code
and its first normalized translation. For example, switching from English
to French can change `en:yogurts` to `fr:yaourts`.

The editor saves changes to the entry and its children together. If another
editor has changed the entry or the child list, copy your pending edits before
reloading the page and applying them to the latest version.

If the connection drops during a save, search for the entry in a new tab
using the new translation. Check its main language and children before
retrying. The previous URL may now belong to a different entry.

Wait for a save to finish before adding or removing more children. If the
entry changes while the delete dialog is open, the editor rejects the stale
confirmation. Reload and verify the entry before opening the dialog again.

### Upgrades and rollbacks

Deploy the editor and API together. Pause writes during upgrades and rollbacks
until editors have copied pending edits, closed any delete dialogs and reloaded
their tabs. Before resuming edits, look up each entry again and check its ID
and children.

An older tab can report success when its separate child update failed after
a rename. An older API can ignore a pending delete confirmation's `If-Match`
header and delete a different entry that now uses the old ID.

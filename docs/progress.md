# Progress and handoff

Keep one consolidated entry per story. Update it only when the user explicitly asks to summarize the work; routine edits do not create entries.

Entry format:
- Date and story (for example, US1 #3)
- What changed (files, endpoints, tables)
- Decisions made (also add them to `decisions.md`)
- Tests: what passes, what is missing
- Next step, and anything that is blocked

## Current sprint

### 2026-12-06 — fix-140-rideshare-quote-check (bug #140, found at the testing party)
**What changed:** the Uber/Lyft quote on a fare report is now checked like the taxi fare, against the route's usual Uber/Lyft fare at that day and hour (`rideshare_route_stats`). `reports/review.py`: `far_from_usual()` (names `taxi`, `rideshare` or both), `review_status()` built on it, `usual_rideshare_fare()`. `reports/forms.py` holds the report when either price is far; `reports/views.py` says which (`HELD_MESSAGES`). `reports/admin.py`: "Usual Uber/Lyft fare" next to the quote. Product Owner decision: check quotes. No model, migration, API or dependency change. Docs: `decisions.md` (bug #140 section).

**Tests:** `RideshareQuoteReviewTests` in `reports/tests/test_fare_reports.py` (the 1/3 and 3x limits, compared with Uber/Lyft not taxi, no quote, too few trips, no row, both far, the three messages, held quote left out of the median, editing back and forth, the admin column). `manage.py test`: 1499 tests, OK (4 skipped), coverage 100%; black, flake8 and the Node tests pass.

**Next step:** PR into `develop`; teammate review. Close #140 by hand after the merge.

### 2026-12-06 — fix-149a-dst-fare-report, part (a) (bug #149; stacked on fix-149-midnight-dst, PR #165)
**What changed:** `NycDateTimeField.to_python` (`reports/forms.py`) reads the typed time as New York time itself: on the night the clocks go back, 1:00–1:59 AM is the first (daylight-time) one; on the night they go forward, 2:00–2:59 AM is refused with a plain message (`TIME_SKIPPED`). Returned in UTC. The field is shared with ride posts (`rides/forms.py`), so their departure time gets the same fix. No model, migration, API or dependency change. Docs: `decisions.md` (bug #149 section).

**Tests:** `ClockChangeTests` in `reports/tests/test_fare_reports.py` (an ordinary evening time, the repeated 1:30 AM, 2:30 AM after the repeat, the skipped 2:30 AM and its message, empty and bad values, a report for 1:30 AM on Nov 1 saves). `manage.py test`: 1497 tests, OK (4 skipped); black, flake8 and the Node tests pass.

**Next step:** PR into `fix-149-midnight-dst` (GitHub moves it to `develop` when #165 is merged), with "Closes #149" noted for a manual close. Then #140 (Product Owner decision first).

### 2026-12-06 — fix-149-midnight-dst, parts (b) and (c) (bug #149, found at the testing party)
**What changed:**
- (c) My routes and My comparisons show the "Saved" date in New York time (`|timezone:"America/New_York"`), so a save at 9:41 PM no longer shows tomorrow's date.
- (b) A day-plan trip whose leave time is earlier than (or the same as) the one before it is the next day, and now uses that day's numbers. `routes/planning.py` gains `leg_day_offsets()`; `day_plan_legs()` uses it for `route_stats` and `route_windows` and adds `day_offset`, `day` and `day_name` to each leg, and `day_plan_calendar()` dates the events from the same offsets. The page shows "(next day, Saturday)" on such a trip, and its Best and Worst lines name its own day. The out-of-order warning stays, and now ends "It is counted as the next day."
- No model, migration, API or dependency change. Docs: `decisions.md` (bug #149 section).

**Tests:** `AfterMidnightLegTests` in `routes/tests/test_day_plans.py` (each leg's day, next-day stats and windows, Sunday to Monday, the page text, the calendar description); one "Saved" date test each in `test_manage_saved_routes.py` and `test_saved_comparisons.py`. `manage.py test`: 1490 tests, OK (4 skipped); black, flake8 and the Node tests pass.

**Next step:** part (a), the 1:30 AM fare report on the clock-change night, after #126 is merged (both change `reports/forms.py`). Then #140 (Product Owner decision first).

### 2026-12-06 — fix-153-phone-header-long-names (bug #153, found at the testing party; built on fix-125)
**What changed:** CSS only. `accounts/css/site-header.css`: at 600px and below the header wraps under the title on inner pages; on the map and Compare (`site-header--one-row`, set in `_site_header.html`) it stays one row and the links scroll sideways inside it; long emails end in "…". `routes/css/routes.css`: `.routes-page` breaks words longer than the card. `zones/css/map.css`: the selection card does the same, and at phone width it no longer ends 29px past the screen. No model, migration, API or dependency change.
- Docs: `decisions.md` (bug #153 section).

**Tests:** `accounts/tests/test_site_header.py` gains `PhoneWidthTests` (the one-row class only on the map and Compare; the CSS rules the fix relies on). `manage.py test`: 1481 tests, OK (4 skipped); black, flake8 and the Node tests pass. Checked in Chrome at 390 x 844 and 1280 x 800, signed in with a 60-character email and 50-character names: no page scrolls sideways; on the map the last link (Sign out) is reachable by scrolling the header.

**Next step:** PR into `develop` with "Closes #153" after #125 is merged (this branch contains #125's commit); teammate review. Check on a real phone on Integration.

### 2026-12-06 — fix-125-shared-header (bug #125, found at the testing party)
**What changed:** one header for every page, `accounts/templates/accounts/_site_header.html` (styles: `accounts/static/accounts/css/site-header.css`), included by `zones/map.html`, `zones/compare.html`, `routes/base.html` and `accounts/base.html` in place of their four copies. Same links in the same order everywhere (Compare, Routes, Plans, Day plans, Comparisons, Fare reports, Shared rides, My rides, Admin for staff), then the own email and Sign out, or Sign in and Sign up. The old header rules in `map.css`, `routes.css` and `accounts.css` are removed. No model, migration, API or dependency change.
- Docs: `decisions.md` (bug #125 section; the US22 "header in two templates" and US23 "Comparisons not in the map header" notes are marked as changed).

**Tests:** new `accounts/tests/test_site_header.py` (same links on the map, Compare, saved-item, fare-report, ride and account pages, signed in and out; Sign out from an inner page; title and Compare / Back to map). Changed on purpose: the map now links to My comparisons (`test_saved_comparisons.py`), the account page links to My routes (`test_manage_saved_routes.py`), and the compare page's header class (`test_compare_page.py`). `manage.py test`: 1478 tests, OK (4 skipped); black, flake8 and the Node tests pass. Checked in Chrome at 1280 px: one line, no sideways scroll.

**Next step:** PR into `develop` with "Closes #125"; teammate review. Merge before #130 (Person 1, `map.html`). Then #153 (phone width) on top of it.
- Sprint goal: TBD (set by the Product Owner)
- Milestone: TBD

## Log

### 2026-12-06 — fix-127-now-fills-form (bug #127, found at the testing party)
**What changed:**
- `routes/static/routes/js/cheapest.js`: "Now" fills Day and Start time with the New York day and time it uses.
- `zones/templates/zones/map.html`: the cheapest-hour Start time takes any minute (`step="60"`); `routes/views.py` docstring updated.
- Docs: `decisions.md` (bug #127 section).

**Decisions made (also in `decisions.md`):** fill the form rather than clear the result; any minute only for the cheapest-hour picker.

**Tests:** 2 new tests in `zones/tests/cheapest.test.js` (Now fills the form and keeps the result; Find after Now asks for the same time), both failing on develop; `routes/tests/test_cheapest.py` checks `step="60"`. Checked in Chrome: Friday 22:00 → Now shows today and the current New York time, the form is valid, and Find sends the same request.

**Next step:** PR into `develop` with "Fixes #127", built on #130 (merge #130 first).

### 2026-12-06 — fix-130-keyboard-zone-select (bug #130, found at the testing party)
**What changed:**
- `zones/templates/zones/map.html`, `zones/static/zones/css/map.css`: "or choose pickup from list" and "or choose dropoff from list" menus under the Pickup and Dropoff rows (`#pickup-choose`, `#dropoff-choose`, class `zone-choose`).
- `zones/views.py`: `zone_choices()` (zones on the map, borough then name) used by the map and Compare views.
- `zones/static/zones/js/filters.js`: the menus select zones through `selectRoute()` and reset; the dropoff menu is disabled without a pickup; Enter or Space on a focused zone calls `clickZone()`.
- `zones/static/zones/js/map.js`: the #143 name-box guard keeps the box of the zone with keyboard focus.
- Docs: `decisions.md` (bug #130 section).

**Decisions made (also in `decisions.md`):** lists and keys, not one of them; one shared zone list for the map and Compare.

**Tests:** new `KeyboardZoneListTests` in `zones/tests/test_zone_selection.py`; 6 new tests in `zones/tests/select_route.test.js` (lists, Enter/Space, other keys, a day plan stop); 1 new test in `zones/tests/map_hover.test.js` (focus keeps the name box). The new tests fail on develop. 1485 Django tests OK (4 skipped), coverage 100%, 205 Node tests OK, black and flake8 pass. Checked in Chrome: Tab reaches a zone and shows its name box, Enter sets the pickup, Space the dropoff, both lists work, mouse hover and click unchanged.

**Next step:** PR into `develop` with "Fixes #130". When #126 lands, its label helper goes into `zone_choices()` / the two templates. Then #127.

### 2026-12-04 — fix-152-line-break-length (bug #152, found at the testing party)
**What changed:**
- `rides/forms.py`: new `MultilineField` (a `CharField` that turns `\r\n` and `\r` into `\n` before the length check). Used by the ride note (post and edit), the message and the content report note. Limits and messages unchanged.
- New `rides/tests/test_line_breaks.py`: the issue's message (10 lines of 49 + "!") and report note (10 lines of 29); text exactly at each limit with `\r\n` line breaks is accepted and stored with `\n`; one character over is refused with the field's message; a lone `\r` becomes `\n`.
- Docs: `decisions.md` (bug #152 section).

**Decisions made (also in `decisions.md`):** normalize on the server (not in the browser), store the normalized text, use the field for every future textarea with a limit. Fare reports have no free-text field, so `reports/forms.py` (being changed for #149 and #140) is untouched.

**Tests:** 10 of the 12 new tests fail before the fix (the "one over" cases already passed). 1464 Django tests OK (4 skipped), coverage 100%, 198 Node tests OK, black and flake8 pass.

**Next step:** PR into `develop` with "Closes #152"; teammate review. After merge, repeat the issue's steps on Integration.
### 2026-12-07 — fix-150-contact-and-lookalike-names (bug #150, found at the testing party)
**What changed:**
- `rides/forms.py`: `contains_contact_details(text)` (used by the post and edit forms): phone numbers may also be written with `/`, `_` or `\` between digits (`PHONE_SEPARATORS`); email addresses written with spaces around `@`, `(at)`/`[at]`/`{at}`, or "at ... dot ..." are refused when they end in a common ending (`EMAIL_ENDINGS`).
- `accounts/forms.py`: display names that differ only in capitals, spaces, dots, dashes and underscores (`NAME_IGNORED_CHARACTERS`, `name_key`) count as taken.
- Tests: new `rides/tests/test_note_contact.py` (the issue's notes, other separators, written-out emails, ordinary notes that must stay allowed, the edit page); `accounts/tests/test_display_name.py` (look-alike names taken, punctuation in the existing name ignored, different names free, own name re-punctuated).
- Docs: `decisions.md` (bug #150 section, notes on the US30 and US31 decisions).

**Decisions made (also in `decisions.md`):** chosen by Shyam, PO to confirm: how strict the contact check is, and that punctuation-only differences make the same display name. Form check only for names (no migration).

**Tests:** the new cases fail before the fix (12 name cases; the note tests can't import the new check, and the old rules miss every new format). 1537 Django tests OK (4 skipped), coverage 100%, 207 Node tests OK, black and flake8 pass.

**Next step:** PO to confirm both choices. PR into `develop` with "Closes #150".

### 2026-12-07 — fix-135-full-posts-count (bug #135, found at the testing party)
**What changed:**
- `rides/forms.py`: `open_posts()` counts the owner's open **and full** posts that haven't departed (`COUNTED_TOWARDS_LIMIT`), so a full post that reopens can't take an owner past 3 open. The limit message now says "(open or full)" and mentions closing or deleting.
- Tests: new `rides/tests/test_post_limit.py` (the issue's steps end to end, full posts count, departed/closed/deleted/removed don't, a full post departing or being closed frees its place, the locked recount, a rider withdrawing from a full post); one test in `test_post_ride.py` now uses an expired full post (full posts used to be excluded).
- Docs: `decisions.md` (bug #135 section, notes on the US31 decisions).

**Decisions made (also in `decisions.md`):** chosen by Shyam, PO to confirm: full posts count towards the limit of 3.

**Tests:** 7 of the 8 new tests fail before the fix (the "don't count" edge case passes both ways). 1536 Django tests OK (4 skipped), coverage 100%, 207 Node tests OK, black and flake8 pass.

**Next step:** PO to confirm. PR into `develop` with "Closes #135"; may need a rebase after #150's PR (#171), which also changes `rides/forms.py`.

### 2026-12-04 — fix-141-reserved-display-names, review change (bug #141, PR #159)
**What changed:** `is_reserved` no longer joins any neighbouring words, which refused "Mo D". Only a run of single letters is joined ("A.D.M.I.N", "A D M I N" are still refused); the site's name is still refused across words ("Taxi Scope"). New tests: short two-word names ("Mo D", "Ad Min", "Sup Port", "Sys Tem") and single letters next to a longer word ("A Dmin") are allowed; more single-letter cases are refused ("A D M I N", "Team M.O.D", "S.T.A.F.F.S"). `decisions.md` bug #141 section updated (the "Mo D" known edge is gone).

**Tests:** the new allowed-name tests fail on the previous rule (11 cases) and pass now. 1460 Django tests OK (4 skipped), coverage 100%, 198 Node tests OK, black and flake8 pass, run against the local Docker database (`taxiscope-db`).

### 2026-12-04 — fix-141-reserved-display-names (bug #141, found at the testing party)
**What changed:**
- `accounts/forms.py`: `is_reserved(name)` replaces the exact-match check. A display name is refused ("That name is reserved. Choose another one.", unchanged) when it contains a reserved word as a whole word, ignoring capitals and splitting at spaces, dots, dashes, underscores, capitals and digits, also spread over neighbouring words ("Taxi Scope") or plural ("Admins"); "taxiscope" is refused anywhere. `RESERVED_NAMES` is now `RESERVED_WORDS` (+ `SITE_NAME`).
- `accounts/tests/test_display_name.py`: names with a reserved word (the issue's "TaxiScope Support" and "Admin Team"), with separators and digits, split by capitals or separators, the site's name inside a word, ordinary names that must stay allowed ("Badminton Fan", "Stafford", "Supporter"), and the issue's steps on `/accounts/display-name/`.
- Docs: `decisions.md` (bug #141 section, note on the US30 reserved names).

**Decisions made (also in `decisions.md`):** whole words (not substrings) so ordinary names pass; the site's name anywhere; names saved before the fix are left alone.

**Tests:** the new tests fail on the old check (38 failing cases) and pass now. 1458 Django tests OK (4 skipped), coverage 100%, 198 Node tests OK, black and flake8 pass.

**Next step:** PR into `develop` with "Closes #141"; teammate review. After merge, check on Integration; existing staff-like names (if any) on Production can be renamed in the admin.

### 2026-11-28 — fix-143-map-hover (bug #143, found at the testing party)
**What changed:**
- `zones/static/zones/js/map.js`: the hover outline is drawn in its own non-clickable pane (`hoverPane`) instead of restyling the zone and calling `bringToFront()`; only one zone is hovered at a time (hovering a new zone clears the old outline and tooltip; leaving the map clears the hover); a name box Leaflet opens for any other zone (it opens them late when a map drag ends) is closed on `tooltipopen`.
- New `zones/tests/map_hover.test.js` (8 tests: one outline and name box at a time, leaving clears them, a missed `mouseout` leaves nothing stuck, a name box opened late for another zone or with no zone hovered is closed, clicking the hovered zone keeps its box, leaving the map clears the hover, a late `mouseout` from an old zone is ignored).
- Docs: `decisions.md` (bug #143 section).

**Decisions made (also in `decisions.md`):** fix the cause (no DOM move on hover) and also track the single hovered zone, rather than only removing `bringToFront()`; also close any name box Leaflet opens for a zone that isn't hovered (the after-drag case).

**Tests:** 198 Node tests OK (the new hover tests fail on the old `map.js`, and the two late-box tests fail without the `tooltipopen` guard). Checked in the browser: hover sweeps leave nothing open; a name box opened for a non-hovered zone closes at once. No Python changes.

**Next step:** check in Chrome locally (issue's steps: Thursday 2:00, sweep Manhattan → Queens → Bronx → Brooklyn → water; also drag the map across zones; pickup/dropoff borders still show; `/compare` still works), then open the PR into `develop` with "Fixes #143". After merge, check on Integration, then on Production after the next release, and comment on the issue for Team 1.

### 2026-11-18 — us42-zone-names (US42 #116, stacked on US41 #115)
**What changed:**
- `Zone.edited_by_admin`, `edited_by`, `edited_at` (`zones/models.py`, migration `zones/0008_zone_admin_edits`, three columns with database defaults).
- `ZoneAdmin` (`zones/admin.py`) is no longer read-only: name and borough (from the TLC boroughs) are editable, zone id read-only, no add or delete; the list shows the flag, who and when, with filters for borough and "edited in the admin"; `save_model` sets the flag and who/when.
- `upsert_zones` (`zones/importer/load.py`) skips zones edited in the admin; both imports use it.
- Docs: `decisions.md` (US42 section, note on the US0a re-import decision), README (Zones in the admin), HLD table and section 38, `CLAUDE.md`, `docs/stories/US42.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: the borough is picked from the TLC list; unticking the flag hands the zone back to the import. Also: only the last edit is kept (who and when); names needn't be unique.

**Tests:** `zones/tests/test_zone_admin.py` rewritten (edit, trim, borough list, no change records nothing, untick, list shows who/when, no add or delete, id can't change) and new `zones/tests/test_zone_names.py` (the new name on the map API, compare page, plans, ride detail and My rides; `import_trips` and `import_rideshare` keep the edit; other zones still follow the lookup; an unticked zone gets the TLC name back). 1322 Django tests OK (4 skipped), coverage 100%, 190 Node tests OK, black and flake8 pass.

**Next step:** merge US41 (#115's PR) first, then open the US42 PR and retarget it to `develop`. PO to confirm the proposed choices. Not tried yet: the admin in a browser, and a real import after an edit.

### 2026-11-18 — us41-cleaning-rules (US41 #115)
**What changed:**
- `CleaningRules` and `CleaningRulesChange` (`zones/models.py`, migration `zones/0006_cleaning_rules`, which creates both tables and the taxi and rideshare records with today's limits). Field validators and `clean()` give a message per field; check constraints refuse the same bad values in the database.
- `zones/importer/clean.py` and `rideshare/clean.py`: the limits are a `Limits` / `RideshareLimits` dataclass passed into `clean_trips` (defaults = the starting values); `rules(limits)` builds the labels with the limits in them. The pipelines pass the limits through.
- `zones/importer/rules.py`: a record to `Limits` and back from the names saved in the import history. `import_trips` and `import_rideshare` read the current limits once at the start, clean with them, print them in the report labels and save them in `ImportRun` (`history.start_run` takes the limits).
- `CleaningRulesAdmin` (`zones/admin.py`): "Cleaning rules", change only (no add or delete), wait limits on the rideshare page only, the change log on the page and the last change on the list. The import history's run page labels rules with that run's limits.
- Docs: `decisions.md` (US41 section, notes in the US0a and US27 cleaning decisions), README ("Cleaning rules"), HLD table and section 37, `CLAUDE.md`, `docs/stories/US41.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: dollars, miles and whole minutes; the minimum distance is editable (exclusive, as the old "> 0"); a full change log with the staff email kept as text. Also: the fare maximum is capped at the fare reports' $500; a change applies from the next import.

**Tests:** new `zones/tests/test_cleaning_rules.py` (starting values, migration vs model values, fare cap = US24 limit, labels at the starting values identical to the old ones, validation messages, database constraints, unit conversion, the cleaning with custom limits for both imports), `test_cleaning_rules_admin.py` (edit, log, messages, no add or delete) and `test_cleaning_rules_import.py` (the next import uses the new limits and saves them; a change during a run applies to the next one; run page labels). `CleaningRules` added to the admin URL check; US40's saved-limits test gains `MIN_DISTANCE_MI`. 1305 Django tests OK (4 skipped), coverage 100%, 190 Node tests OK, black and flake8 pass. Old vs new cleaning on 400,000 random edge-case trips: identical kept rows and per-rule counts for both imports.

**Next step:** open the PR into `develop`. PO to confirm the proposed choices. Not tried yet: a real March 2026 import with old and new code on a laptop (identical report and statistics rows expected), and the admin pages in a browser.

### 2026-11-17 — us40-import-history (US40 #114, stacked on US39 #113)
**What changed:**
- `ImportRun` (`zones/models.py`, migration `zones/0005_import_run`, creates one table `zones_importrun`): import, months, who, status, start/finish, the report's totals, removed per rule (JSON), cells and small cells, `MIN_TRIP_COUNT` used, zones loaded, cleaning limits (JSON), the report text, the error.
- `zones/importer/history.py`: `start_run` (saves `running` before the import, closes earlier unfinished runs of the same import), `record_success`, `failure_recorded` (marks `failed` on any exception including Ctrl-C, re-raises unchanged), `--by` argument and the OS-user default. `import_trips` and `import_rideshare` call it; `report.small_cells` is shared by the report and the record. Pipelines, cleaning and loading unchanged.
- `ImportRunAdmin` (`zones/admin.py`), a `ReadOnlyModelAdmin`: "Import history", newest first, filters for import and status, run page with removed rows per rule, limits and the report.
- Docs: `decisions.md` (US40 section), README ("Import history", `--by` in the import and AWS-load sections, staff list), HLD table and section 36, `CLAUDE.md`, `docs/stories/US40.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: `--by` or the OS user; argument errors save no record; a failed run keeps its counts empty; an unfinished run is closed as failed by the next run of the same import; the history is kept forever.

**Tests:** new `zones/tests/test_import_history.py` (both commands: success numbers equal the printed report, failures for a bad file, a failed download, a write error, an error without a message, Ctrl-C, saving the failure failing; argument errors; `--by`; stuck runs; real-commit rollback tests for both imports) and `zones/tests/test_import_run_admin.py`; `ImportRun` added to the admin URL check. Existing import tests unchanged. 1258 Django tests OK (4 skipped), coverage 100%, 190 Node tests OK, black and flake8 pass. By hand on scratch databases: March 2026 taxi and rideshare with old and new code (identical reports and row md5s, same time and memory within run-to-run noise), a `kill -9` run, a corrupt-file run, and the admin as staff, rider and guest over HTTP on `runserver 8001`.

**Next step:** merge US39 (#128) first, then open the US40 PR and retarget it to `develop`. PO to confirm the proposed rules. The migration reaches the shared AWS database through the Integration deploy; not tried against AWS.

### 2026-11-17 — us39-admin-staff (US39 #113)
**What changed:**
- `accounts/management/commands/create_staff.py` (asks for the email unless `--email`, and the password twice with no echo; validators; refuses without a terminal; `--existing` promotes an existing account) and `remove_staff.py` (`--email`; clears the staff flags, keeps the account).
- `accounts/admin.py`: admin site titles, `StaffSignInForm` (in `accounts/forms.py`: "Email", lowercased, one error message) as the admin sign-in form, Groups unregistered, `AccountAdmin` replacing Django's User admin (no password or hash, no reset page, staff flags read-only, only "Active" editable, no add).
- `zones/admin.py`: `ReadOnlyModelAdmin` and a read-only `ZoneAdmin`.
- "Admin" link for active staff: `accounts/templates/accounts/_admin_link.html`, included in `zones/map.html`, `zones/compare.html`, `routes/base.html` and `accounts/base.html` (small CSS in `accounts.css`).
- Docs: README "Staff accounts (the admin)", `decisions.md` (US39 section, HTTPS open item), HLD section 35, `CLAUDE.md` (Admin), `accounts.md` section 5, `docs/stories/US39.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: staff are superusers (no groups); our own `create_staff` command; an existing email needs `--existing`; `remove_staff` keeps the account; the Accounts admin shows only email, display name, flags and dates; no admin sign-in on AWS until HTTPS, use it on a laptop against the shared database meanwhile.

**Tests:** new `accounts/tests/test_admin_access.py` (staff sign-in; guest and rider refused on all 47 admin URLs with GET and POST, plus a catch-all URL, actions and self-promotion; Admin link on the four headers; Accounts admin), `accounts/tests/test_staff_commands.py`, `zones/tests/test_zone_admin.py`. 1215 Django tests OK (4 skipped), coverage 100%, 190 Node tests OK, black and flake8 pass, no migration. Checked by hand with `runserver 8001` against the local data.

**Next step:** US40 #114 (ImportRun, read-only admin via `ReadOnlyModelAdmin`) on top of this branch. PO to confirm the proposed rules. HTTPS is still needed before the admin is used on AWS. The `eb ssh` steps in the README are untried.

### 2026-11-15 — us38-report-content (US38 #101, stacked on US37 #99)
**What changed:**
- `ContentReport` (`rides/models.py`, migration `rides/0006_content_report`, creates one table): reporter (CASCADE), post or message (exactly one), reason, note up to 300 characters, `reported_text` snapshot, status, `created_at`; unique per reporter and item.
- `rides/reporting.py` (who can report what, the snapshot, saving once), `ContentReportForm` in `rides/forms.py`, `GET/POST /rides/<id>/report/` and `/rides/messages/<message-id>/report/` (`rides/views.py`, `rides/urls.py`, `rides/templates/rides/report.html`).
- "Report this post" on the post page (not for the owner) and "Report" under each received message, also for polled messages (`rides/static/rides/js/conversation.js`). Styles in `routes.css`.
- `ContentReportAdmin` in `rides/admin.py`: filters for reason and status, the reported content, read-only report fields, close/reopen actions.
- Docs: `decisions.md` (US38 section), HLD section 34, `CLAUDE.md` data model, `docs/stories/US38.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: own content, deleted posts and others' conversations are 404; reports keep a text snapshot; a reported rider deleting their account deletes the reports on their content; the reporter sees "Reported" on what they reported.

**Tests:** new `rides/tests/test_report_content.py` (every acceptance criterion: reporting posts and messages, once per item in the page and the database, admin list, filters and closing, privacy for the reported rider, own-content 404s, validation) and one new test in `zones/tests/conversation.test.js`. Full Django suite OK (1156 tests, 4 skipped), Node tests OK, `black --check .` and `flake8` pass.

**Next step:** merge US37 first, then this PR (it contains US37's commits until then). PO to confirm the proposed rules.

### 2026-11-15 — us37-my-rides (US37 #99)
**What changed:**
- `GET /rides/mine/` (`rides/views.py` `my_rides_view`, `rides/urls.py`, `rides/templates/rides/my_rides.html`), built by the new `rides/my_rides.py`: "My posts" (status, seats left, interested riders with status, "New" tag and unread counts) and "Rides I've asked to join" (Pending, Accepted, Declined, Closed or Deleted, with unread counts). "Show past rides" (`?past=1`) shows rides that left more than 7 days ago.
- `RideInterest.owner_seen_at` (migration `rides/0005_interest_owner_seen`, existing rows marked seen); the owner's post page marks its riders seen and shows "New" on them.
- "My rides" link with a badge (unread messages + new interested riders) in the nav of `routes/base.html`, the map and Compare (`rides/templates/rides/_nav_link.html`, context processor `rides.context_processors.ride_badge` in `settings.py`). Styles in `routes.css` and `map.css`.
- "Your ride updates" moved from `/rides/` to My rides; `/rides/` links to My rides. Two older tests now check My rides instead.
- Docs: `decisions.md` (US37 section), HLD section 33, `CLAUDE.md` data model, `docs/stories/US37.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: opening the post page clears "new interested riders"; past rides with something unread or new stay visible; withdrawn conversations with messages are listed as "Withdrawn"; deleted posts are left out of "My posts".

**Tests:** new `rides/tests/test_my_rides.py` (every acceptance criterion: both lists and all statuses, unread counts and clearing, the badge on several pages and clearing, the 7-day rule, access and display names). Rides suite OK, `black --check .` and `flake8` pass.

**Next step:** PO to confirm the proposed rules. US38 #101 (report a post or message) is stacked on this branch.

### 2026-11-15 — us36-message-riders (US36 #98)
**What changed:**
- `RideMessage` (`rides/models.py`, migration `rides/0004_ride_message`, creates one table): post, sender and receiver (all CASCADE), text up to 500 characters, `sent_at`, `read_at`; database checks for empty text and messages to oneself.
- `rides/messaging.py`: who can open a conversation, the read-only reasons, the 30-per-hour limit, read marking and the JSON shape. `RideMessageForm` in `rides/forms.py`.
- `GET/POST /rides/<id>/messages/<rider-id>/` (conversation page and send) and `GET .../new/?after=` (JSON) in `rides/views.py` and `rides/urls.py`; template `rides/templates/rides/conversation.html`; `rides/static/rides/js/conversation.js` polls every 15 seconds only while the page is visible. Links from the post page (both sides) and from "Your ride updates". Styles in `routes/static/routes/css/routes.css`.
- Docs: `decisions.md` (US36 section), HLD section 32, `CLAUDE.md` data model, `docs/stories/US36.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: declined and withdrawn riders' conversations become read-only; closed posts can still be messaged; the hourly limit counts all of a sender's conversations.

**Tests:** new `rides/tests/test_messages.py` (40: sending both ways, access 404s, validation, polling JSON, read-only after 24 hours and on deletion, the hourly limit, account deletion, links) and `zones/tests/conversation.test.js` (8: 15-second checks, no checks while hidden, check on return, read-only stop, escaping). Full suite OK; `rides/messaging.py` at 100%.

**Next step:** US37 #99 (My rides) can show unread counts from `read_at` and list conversations. PO to confirm the proposed rules.

### 2026-11-14 — us35-edit-post (US35 #97, built on US34 #96)
**What changed:**
- `GET/POST /rides/<id>/edit/` (departure, seats and note of an open, upcoming post; `RidePostEditForm` in `rides/forms.py`), `POST /rides/<id>/close/` and `GET/POST /rides/<id>/delete/` with a confirmation page (`rides/views.py`, `rides/templates/rides/edit_ride.html`, `delete_ride.html`).
- New status `deleted` (migration `rides/0003_deleted_post` widens the status field and check constraint). Deleting marks the post deleted and clears its note; its page returns 404 for everyone; interest rows stay so riders see a notice.
- `rides/interest.py`: deleted posts block interest and owner actions and can't be viewed.
- "Your ride updates" on `/rides/` lists closed and deleted rides the rider showed interest in.
- Docs: `decisions.md` (US35 section), HLD section 31, `CLAUDE.md` data model, `docs/stories/US35.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: only an open, upcoming post can be edited (not a full one); zones can't be edited; delete keeps a minimal record so riders see a notice; a closed post stays visible to the owner and to riders who showed interest.

**Tests:** `rides/tests/test_edit_close_delete.py` (13: every acceptance criterion, posting rules on edit, the open-post slot freed by delete, non-owner 404s) and the deleted-post guard in `rides/tests/test_owner_guards.py`. Full suite OK.

**Next step:** US37 should move "Your ride updates" to My rides and hide old ones. US36 can make conversations read-only when the post status is `deleted`.

### 2026-11-14 — us34-accept-decline (US34 #96)
**What changed:**
- Added owner-only Accept, Decline and Undo acceptance actions on the ride post page. `manage_owner_interest` locks the post and interest rows in one transaction before changing capacity.
- Accepted riders use seats; accepting the last seat makes the post Full and hides it from search. Undoing an acceptance or an accepted rider withdrawing frees the seat. Accepted riders see “You're in” and other accepted riders' display names.
- Updated `rides/interest.py`, `rides/models.py`, `rides/views.py`, `rides/urls.py`, templates, styles, and the story and design documentation. No new table or migration was needed.

**Decisions made (also in `decisions.md`):** Proposed for PO confirmation: undo returns a rider to Pending; declined interests remain final; accepted riders may withdraw; undo is blocked after departure. A closed post remains closed after undo.

**Tests:** `rides/tests/test_accept_decline.py` has 16 tests, including concurrent accepts for the last seat. On the stacked US35 branch, `rides/tests/test_owner_guards.py` adds 6 owner-action guards and a deleted-post guard; 101 focused rides tests pass and `rides/interest.py` reaches 100% coverage. The one-seat detail regression test, `black --check .`, and `flake8` pass. The earlier full local Django run completed 1039 tests with 4 skipped and 2 existing Windows `strftime` errors; the reviewer reports CI passing on commit `54da3c4`.

**Next step:** Review and merge US34 before the stacked US35 PR #107; confirm the proposed rules with the PO.

### 2026-11-11 — us31-rideshare-offer (US31 #93, stacked on US30 #92)
**What changed:**
- New app `rides`: `RidePost` (`rides/models.py`, migration `rides/0001_ride_post`, creates one table) with `objects.open(now)` and `status_label()` ("Expired" worked out when read). Registered in the admin.
- `RidePostForm` (`rides/forms.py`), `GET/POST /rides/new/` and the owner-only `GET /rides/<id>/` (`rides/views.py`, `rides/templates/rides/`). Uses US30's `display_name_required`.
- "Post a shared ride" link in the trip summary (`zones/templates/zones/map.html`, `rides/static/rides/js/share-ride-link.js`), styles in `routes/static/routes/css/routes.css`.
- Docs: `decisions.md` (US31 section), HLD section 27, `CLAUDE.md` data model, `docs/stories/US31.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: 14 days from the moment of submitting, closed posts stay "Closed" after departure, email addresses and phone numbers refused in the note, post page owner-only until US32/US33, no edit or close until US35.

**Tests:** new `rides/tests/test_post_ride.py` (54: model, database checks, every validation and message, the 3-open limit including expired/full/closed/other riders and a race, default departure, the form page, guests, display name first, CSRF, owner-only page, escaped note, no `@` on the pages, map link) and `zones/tests/share_ride_link.test.js` (5). Full suite 945 (4 skipped), 171 Node tests, coverage 100.00%, black and flake8 clean. Checked on `runserver 8001` with two local accounts plus one without a display name.

**Next step:** merge US30 #92 first, then retarget this PR to `develop`. PO to confirm the proposed rules. US32 #94 (search at `/rides/`) should list `RidePost.objects.open()` and show `display_name_of(post.owner)`.

### 2026-11-11 — us30-display-name (US30 #92)
**What changed:**
- `accounts.Profile` (`accounts/models.py`, migration `accounts/0001_profile`, creates one table): one display name per user, `OneToOneField` with CASCADE, unique index on `Lower(display_name)`. Registered in the admin.
- `DisplayNameForm` (`accounts/forms.py`), page `GET/POST /accounts/display-name/?next=` (`accounts/views.py`, `display_name.html`), "Display name" section on My account (`account.html`, shared `_display_name_form.html`).
- `accounts/display_name.py`: `display_name_of(user)` and the `display_name_required` decorator for the ride-sharing views (US31, US33, US36).
- Docs: `decisions.md` (US30 section), HLD section 26, `CLAUDE.md` data model, `docs/accounts.md` section 4, `docs/stories/US30.md`.

**Decisions made (also in `decisions.md`):** proposed, to confirm with the PO: A to Z letters only, spaces trimmed and collapsed, at least one letter or number, not the start of the rider's own email, a reserved-name list, no profanity filter (admins rename in the admin), change any time but no removing.

**Tests:** new `accounts/tests/test_display_name.py` (37: every rule and message, case-insensitive uniqueness in the form and the database, a name taken between checking and saving, set/change on My account, `next` and unsafe `next`, guests, CSRF, the decorator, account deletion). Full suite 891 (4 skipped), 166 Node tests, coverage 100.00%, black and flake8 clean. Checked on `runserver 8001` with two local accounts.

**Next step:** PO to confirm the proposed rules. US31 #93 (stacked on this branch) is the first view to use `display_name_required`.

### 2026-11-08 — us29-surge-overlay (US29 #76, stacked on US27c #84 / US27d #85)
**What changed:**
- `GET /api/zones/:id/surge` (`zones/views.py`, `zones/urls.py`), backed by `surge_grid` in `zones/stats.py`, reading `RideshareZoneHourStats`. New setting `SURGE_FARE_PER_MILE_RATIO = Decimal("1.25")`.
- "Show likely surge hours" toggle, legend and cell marks on the heatmap (`zones/templates/zones/map.html`, `zones/static/zones/js/heatmap.js`, `map.css`). The map view passes the ratio and `MIN_TRIP_COUNT` to the legend. The compare page's grids are unchanged.
- Docs: `decisions.md` (US29 section), High Level Design section 24, `CLAUDE.md` API list, `docs/stories/US29.md`.

**Decisions made (also in `decisions.md`):** the story's proposed rule (fare per mile at least 1.25 x the zone's median counted hour, at least 5 trips), pending PO confirmation; exact median for the rule, rounded only for display; too-few-trip hours never marked and left out of the median; wait needs its own 5 valid waits; overlay off by default and fetched on demand.

**Tests:** new `zones/tests/test_surge_api.py` (rule, median, minimums, settings, endpoint, 404, template) and `zones/tests/surge_overlay.test.js` (on/off, marks, hover text, too-few-trip cells, zone change, late answers, no data, errors). `manage.py test` and `node --test zones/tests/*.test.js`: all OK; black 25.9.0 and flake8 clean.

**Next step:**
- Confirm the rule with the Product Owner (ratio 1.25, median of hours rather than trip-weighted). A different ratio is a one-line change in `settings.py`.
- The branch starts from `us27c-aggregate-store` because the rideshare models are not in `develop` yet. Open the PR after US27c/US27d merge into `develop`.
- Check how many hours get marked on the real March to May data (Integration) before the demo.
### 2026-11-08 — us28-taxi-vs-rideshare (US28 #75, stacked on US27c #84 / US27d #85)
**What changed:**
- `GET /api/routes/rideshare?from=&to=&day=&hour=` (`zones/views.py`, `zones/urls.py`), backed by `rideshare_route_stats` in `zones/stats.py`. Reads `RideshareRouteHourStats` (with `to`) or `RideshareZoneHourStats` (without). `/api/routes` and the new endpoint now share one validation helper, `_route_query`; `/api/routes` responses are unchanged.
- "Taxi vs. rideshare" section in the trip summary (`zones/templates/zones/map.html`, `zones/static/zones/js/rideshare.js`, styles in `map.css`): average fare before tip, fare range, duration, and the rideshare wait, side by side, plus which was cheaper and by how much.
- Docs: `decisions.md` (US28 section), High Level Design section 24, `CLAUDE.md` API list, `docs/stories/US28.md`.

**Decisions made (also in `decisions.md`):** same keys as `/api/routes` plus `avg_wait_min`; wait needs its own 5 valid waits; compared on `fare_avg` in whole cents, verdict only when both sides have enough data; section only with both zones; labeled historical, not live prices.

**Tests:** new `zones/tests/test_rideshare_routes_api.py` (stats function, endpoint, validation, template) and `zones/tests/rideshare.test.js` (side by side, verdict both ways and equal, "Not enough data" per side, null wait, reloads on zone/day/hour, stale responses, errors). `manage.py test`: all OK; `node --test zones/tests/*.test.js`: all OK; black 25.9.0 and flake8 clean.

**Next step:**
- The branch starts from `us27c-aggregate-store` because the rideshare models are not in `develop` yet. Open the PR after US27c/US27d merge into `develop` (or rebase onto `develop` then).
- Check on Integration once the March to May rideshare data is loaded (US27d runbook).
- Not pushed; the user does all the git.

### 2026-11-07 — us27d-command-load, PR 3 (US27d #85, part of US27 #74, stacked on PR #87 and #86)
**What changed:**
- `python manage.py import_rideshare --month YYYY-MM [--month ...] [--data-dir PATH]` (`zones/management/commands/import_rideshare.py`) and `zones/importer/rideshare/pipeline.py`: download every missing month and check every file first, then read, clean and aggregate all months in batches, then one `load_rideshare`.
- Report: `zones/importer/report.py` takes the rules, adds "Waits left out of the average" for rideshare, widens the label column to the longest label, and counts small cells with `settings.MIN_TRIP_COUNT`. The taxi report looks the same.
- `zones/importer/rideshare/load.py`: the replace is now one `TRUNCATE` of both rideshare tables (after `SET CONSTRAINTS ALL IMMEDIATE`) in the same transaction. The taxi import keeps DELETE. `repeated_months` shared by both commands.
- Docs: README ("Import the rideshare data" and the AWS load runbook), HLD (data import component and §9.4), `decisions.md` (US27d section), PR 3 scope in `docs/stories/US27.md`.
- Local database: March to May 2026 rideshare statistics loaded (43,185 zone cells, 4,524,149 route cells, route table 733 MB).

**Decisions made (also in `docs/decisions.md`):** TRUNCATE for the rideshare replace (PO); run deferred FK checks before it; download and check all files before reading; report reuse with the waits line; small-cell count from `MIN_TRIP_COUNT`; AWS load as a manual runbook.

**Tests:** `test_import_rideshare_command.py` (15: several months, batches equal one read including the report, report per rule and in total, twice gives the same rows, fewer months, failure while writing, bad file and failed download before any trip is cleaned, download of a missing month, repeated/missing/bad month), `test_rideshare_load.py` (+3: TRUNCATE of the two rideshare tables only, taxi still DELETE, rollback after a real commit in a `TransactionTestCase`), `test_importer_report.py` (+5). Eight deliberate mutations caught. Full suite 813 (4 skipped), 145 Node tests, coverage 100.00%, black and flake8 pass. Real data: two full runs, 132 s and 115 s, peak RSS 2.15 GB, identical rows, no size growth.

**Next step:** merge #86, then #87, then this PR, retargeting each to `develop`. After the Integration deploy has migrated, the PO runs the README runbook to load March to May into the shared RDS database (not done yet). Then US28 #75 and US29 #76.

### 2026-11-07 — us27c-aggregate-store, PR 2 (US27c #84, part of US27 #74, stacked on PR #86)
**What changed:**
- Models `RideshareZoneHourStats` and `RideshareRouteHourStats` (shared abstract `RideshareStats`), migration `zones/0004_rideshare_stats` (creates the two tables only).
- `zones/importer/rideshare/aggregate.py`: partial totals per batch with wait (valid only), wait count and miles in hundredths; `Totals` merges batches and months in large steps; `finalize` gives the averages, with a null wait where no wait is valid.
- `zones/importer/rideshare/load.py`: `load_rideshare` upserts zones, deletes both rideshare tables and fills them with COPY in one transaction, then ANALYZE. Fare per mile = total fare cents / total mile hundredths, rounded half up.
- Taxi helpers made reusable without changing taxi results: `partial_totals(**extra)`, `combine_partials(merge=)`, `MERGE`, `ratio_to_cents_decimal`, `stat_fields`, `analyze_stats(models)`.
- Docs: the two tables in the HLD data model, a new section in `decisions.md`, the PR 2 scope in `docs/stories/US27.md`.
- Local database: migrated, and March 2026 rideshare statistics loaded (42,931 zone cells, 3,062,385 route cells).

**Decisions made (also in `docs/decisions.md`):** `fare_per_mile` nullable (miles rounding to 0); zone table FK named `zone`; no FK index on `zone`/`pickup_zone` (the unique index covers them); ANALYZE after the commit; merge every 4M partial rows; no VACUUM after the replace.

**Tests:** `test_rideshare_aggregate.py` (16), `test_rideshare_load.py` (12), `test_rideshare_models.py` (7); `make_kept` in `rideshare_helpers.py`. Eight deliberate mutations (no transaction, wait count over all trips, merging only the last batch, rounding to even, and more) were each caught. Full Django suite 790 (4 skipped), 145 Node tests, coverage 100.00%, black and flake8 pass. March real-data numbers are in `decisions.md`.

**Next step:** after #86 merges, retarget this PR to `develop`. Then PR 3, US27d #85: the `import_rideshare` command (months loop: `read_batches` → `clean_trips` → `Totals.add`, then `load_rideshare`), the report, README, and the March to May load (local, then AWS once from the PO's laptop). Plan for the route table at about twice its fresh size on RDS after a replace.

### 2026-11-07 — us27-rideshare-import, PR 1 (US27a #82 + US27b #83, part of US27 #74)
**What changed:**
- New package `zones/importer/rideshare/`: `download.py` (`fhvhv_tripdata_YYYY-MM.parquet` into `data/raw/`), `read.py` (`read_batches`: batches of 262,144 trips, only the 16 needed columns, renamed; provider and shared flags as booleans made in Arrow; missing columns are a `TripFileError`), `clean.py` (8 rules, first-failed-rule counting, `wait_valid` separate from removal, fare before tip and miles in integer units, `add_removed` across batches).
- Shared helpers, taxi behaviour unchanged: `ensure_file(url, path)` in `zones/importer/download.py` (`ensure_trip_file` calls it); `duration_seconds` and `remove_failed` in `zones/importer/clean.py` (the taxi `clean_trips` uses them).
- `docs/stories/US27.md` (the split into #82 to #85), a row in `docs/stories/README.md`, and two sections in `docs/decisions.md` (the PO's 12 decisions, and the read/clean choices with the March to May numbers).
- Downloaded the April and May 2026 files (same schema as March) into `data/raw/` with the new code.

**Decisions made (also in `docs/decisions.md`):** the PO's 12 US27 decisions; rule order with "other provider" second; a shared flag other than exactly "N" (including missing) counts as shared; "fare not positive" also needs `base_passenger_fare > 0`; wait and duration in whole seconds.

**Tests:** `zones/tests/test_rideshare_download.py` (5), `test_rideshare_read.py` (11), `test_rideshare_clean.py` (27, including boundaries for every rule and one batch versus five giving identical output and counts), helper `zones/tests/rideshare_helpers.py` (the real 25-column schema). Seven deliberate mutations of the rules were each caught. Full Django suite (755, 4 skipped) and all 145 Node tests pass; coverage 100.00%; black and flake8 pass.

**Next step:** PR 2, US27c #84: `RideshareRouteHourStats` and `RideshareZoneHourStats`, partial totals per batch and month, fare per mile and wait, one-transaction COPY replace. Then PR 3, US27d #85: the `import_rideshare` command, report, README and HLD, and the March to May load (local, then AWS once from the PO's laptop).

### 2026-11-03 — us23-save-comparison (US23 #70)
**What changed:**
- Model `routes.SavedComparison` (user, name, zone A, zone B, created_at; CASCADE links; unique name per user; database check zone A ≠ zone B) and migration `routes/migrations/0004_saved_comparison.py`.
- `routes/forms.py`: `ComparisonNameForm`, `SavedComparisonForm` (zones on the map only, A ≠ B, race on the name handled like saved routes). `routes/views.py` and `routes/urls.py`: `POST /comparisons/save/`, `/comparisons/` (My comparisons), `/comparisons/<id>/open/`, `/rename/`, `/delete/`. New templates `my_comparisons.html`, `rename_comparison.html`, `delete_comparison.html`; "Comparisons" in the routes pages' nav (`routes/base.html`).
- Compare page: "Saved comparison: <name>", "My comparisons" link, and a "Save this comparison" row at the bottom of the card (new `routes/static/routes/js/save-comparison.js`; guests get "Sign in to save comparisons" that comes back to the same comparison). `zones/views.py` `compare_view` takes the saved comparison's zones. `compare.js` sends `taxiscope:compare-changed` after every change and keeps `/comparisons/<id>/open/?day=&hour=` while A and B are the saved pair, then switches to `/compare/?a=&b=&day=&hour=` and hides the heading.
- `docs/decisions.md` (US23 section) and High Level Design §20. No new dependency; the map page is unchanged.

**Decisions made (also in `docs/decisions.md`):** `CheckConstraint(condition=…)` for A ≠ B on top of the form check; A/B stored in the order picked; on an opened saved comparison `a=`/`b=` in the address are ignored and day/hour are not stored; once the pair changes the saved address does not come back; "My comparisons" linked from the compare card and the routes pages, not the map header.

**Tests:** `routes/tests/test_saved_comparisons.py` (40: save, name rules, A ≠ B in the form and the database, zones on the map only, 401/405/CSRF, races, deleting the user and the account page, list/open/rename/delete, another user's comparison 404, guest redirects, links), `zones/tests/save_comparison.test.js` (7), `zones/tests/compare.test.js` (+4: change event, saved address). Full Django suite (622, 4 skipped) and all 137 Node tests pass; black, flake8 and `makemigrations --check` pass.

**Next step:** check by hand: save from the compare page signed in and as a guest (sign in and come back), open, rename and delete from My comparisons, and the address switching from the saved one to `/compare/` after changing a zone.

### 2026-11-03 — us22-compare-zones (US22 #69)
**What changed:**
- New public page `GET /compare/` (`zones/views.py` `compare_view`, `zones/urls.py` `zones:compare`, `zones/templates/zones/compare.html`, `zones/static/zones/js/compare.js`, `zones/static/zones/css/compare.css`): the map's header, filters, demand colours and legend (`map.js` unchanged), a compare card (A/B rows with ×, "or choose from list", Swap A ↔ B, a table with average fare and range, typical time, trips this hour, busiest hour, the cheaper/faster marks), and a weekly pattern strip with both heatmaps on one colour scale. No new API endpoint, no migration, no new dependency.
- `zones/static/zones/js/heatmap.js`: the 7×24 drawing is now `TaxiScopeHeatmap.renderGrid` / `valueRange`; the map's heatmap panel is unchanged.
- Map page: a "Compare" header link and `zones/static/zones/js/compare-link.js`, which carries the map's day, hour and pickup. Rendered map HTML before/after (guest and signed in) differs only by those two lines.
- `docs/decisions.md` (US22 section) and High Level Design §19.

**Decisions made (also in `docs/decisions.md`):** compare is its own page and the map page stays as it was; columns read `/api/routes` without `to`; a click fills the first empty side and a third zone replaces B; marks compared at the shown precision, in one sentence for one winner or two short sentences otherwise; the real trip count stays visible under 5 trips; `reloadZones` copied from `filters.js`; header markup copied into `compare.html` (shared include later). Added beyond the acceptance criteria: fare-meaning line, address state, carry-over link, choose from list, Swap, busiest hour.

**Tests:** `zones/tests/test_compare_page.py` (29, incl. the map page's Compare link and that it has none of the compare page), `zones/tests/compare.test.js` (28), `zones/tests/compare_link.test.js` (4), `zones/tests/heatmap_grid.test.js` (8; its 4 map-panel tests passed on the old `heatmap.js` before the refactor). Full Django suite (582, 4 skipped) and all 126 Node tests pass; black, flake8 and `makemigrations --check` pass.

**Next step:** check the compare page in the browser (header wrap, strip height and legend, A/B badges, the selected-hour outline and colour key); then US23 #70 (save a comparison) on a branch on top of this one.

### 2026-10-31 — us21-day-plan-calendar (US21 #50, part 2)
**What changed:**
- `routes/planning.py` `day_plan_calendar(plan, stops, now, weekly=False)`: one `CalendarEvent` per leg from `day_plan_legs()`, the button label and the no-data warning.
- New endpoint `GET /day-plans/<id>/calendar.ics` (`routes/views.py` `day_plan_calendar_ics`, `routes/urls.py`). The day plan page now takes its legs from `day_plan_calendar()`, so the page, the button and the file agree (no extra queries).
- Day plan page (`routes/templates/routes/day_plan_detail.html`): calendar form under the trips (warning, "Repeat every week", button with the date).
- `docs/decisions.md` (new US21 part 2 section, replacing the "second part of US21" line in US20) and a paragraph at the end of High Level Design §17.

**Decisions made (also in `docs/decisions.md`):** the first leg's leave time picks the date; a leave time earlier than or equal to the previous leg's moves that leg and the ones after it to the next day (changed after review); end = start + rounded typical duration, zero-length without data; reminder 15 minutes before each event; UIDs `dayplan-<id>-leg-<n>@taxiscope`.

**Tests:** `routes/tests/test_day_plan_calendar.py` (27). One US20 test narrowed: an in-order plan must not show the out-of-order warning (it checked for any "⚠", and the calendar warning also uses one). Full Django suite (553, 4 skipped) and all 86 Node tests pass; black, flake8 and `makemigrations --check` pass.

**Next step:** check the downloaded file by hand in Google Calendar and Apple Calendar.

### 2026-10-31 — us20-day-plans, Pass B (US20, #49)
**What changed:**
- `routes/day_plans.py`: `move_stop`, `reorder_stops`, `remove_stop`, `add_stop`, `set_leave_time` and `DayPlanError`; every change locks the plan row and renumbers row by row.
- `routes/forms.py`: `DayPlanDayForm`, `StopTimeForm`, `AddStopForm` (zones with a shape, borough then name), `MoveStopForm`. `routes/views.py` and `routes/urls.py`: change day, set leave time, add, move, remove, reorder (JSON), delete (confirmation page `delete_day_plan.html`).
- Day plan page: day form, a row per stop (drag handle, leave time, ↑ ↓, Remove), add-stop form, Delete link; My day plans has a Delete link. `routes/base.html` has a `scripts` block.
- SortableJS 1.15.6 vendored in `routes/static/routes/vendor/sortable/` (sha256 in `docs/decisions.md`); new `routes/static/routes/js/day-plan-sort.js`.
- Map builder: a disabled "Save day plan" explains why in its title.
- Review follow-up: stop rows on the day plan page are numbered again; the stop-count messages are shared constants in `routes/day_plans.py` (`TOO_FEW_STOPS`, `TOO_FEW_TO_REMOVE`, `TOO_MANY_STOPS`), used by the forms, the rules and the page.
- `docs/decisions.md` (reorder/remove/add, pages, SortableJS) and the rest of High Level Design §18.

**Decisions made (also in `docs/decisions.md`):** blocked or invalid edits re-render the plan page with the message and status 400; the reorder endpoint takes comma-separated stop ids and returns JSON; SortableJS pinned and vendored.

**Tests:** `routes/tests/test_day_plan_edits.py` (40: rules from the worked example, views, and ownership/sign-in/method/CSRF for every endpoint), `zones/tests/day_plan_sort.test.js` (6), `zones/tests/day_plan.test.js` (+1, Save title). Two Pass A page tests updated for the new stop rows and the add-stop query. Full Django suite (526, 4 skipped) and all 86 Node tests pass; black, flake8 and `makemigrations --check` pass.

**Next step:** check the day plan page in the browser (drag and drop, buttons); then US21 part 2, the day plan calendar export.

### 2026-10-31 — us20-day-plans, Pass A (US20, #49)
**What changed:**
- Models `routes.DayPlan` and `routes.DayPlanStop`, migration `routes/migrations/0003_day_plan.py`. `routes/day_plans.py`: `create_day_plan()`, `out_of_order_warning()`.
- `routes/forms.py` `DayPlanForm`; `POST /day-plans/save/` (`save_day_plan`); `GET /day-plans/` (`my_day_plans`) and `GET /day-plans/<id>/` (`open_day_plan`, read-only). `routes/planning.py` `day_plan_legs()`.
- Map: Day plan block under the Pickup/Dropoff rows (`zones/templates/zones/map.html`, `zones/static/zones/css/map.css`, new `routes/static/routes/js/day-plan.js`), reworked after manual testing: "+ Add stop" arms one map click per stop, the newest leg becomes the selection, and the day and newest leave hour sync with the header filters. `filters.js`: `selectRoute` accepts a null dropoff; new `taxiscope:set-time`, `taxiscope:stop-picking` and `taxiscope:stop-picked` events. "Day plans" link in the map header and a new nav on the routes pages (`routes/templates/routes/base.html`).
- `docs/decisions.md` (US20 section, Pass A bullets) and High Level Design §18 (first part).

**Decisions made (also in `docs/decisions.md`):** chain of 3–10 stops, leave time on every stop but the last; unique `(day_plan, position)`; two queries per leg, not batched; builder defaults (map hour, then +1 hour, at most 23:45); calendar export of a day plan is US21 part 2, after US20.

**Tests:** `routes/tests/test_day_plans.py` (45), `zones/tests/day_plan.test.js` (24), `zones/tests/select_route.test.js` (+7: null dropoff, set-time, stop picking). Full Django suite (486, 4 skipped) and all 79 Node tests pass; black, flake8 and `makemigrations --check` pass.

**Next step:** Pass B: change day and leave times, add/remove/move/reorder stops (SortableJS 1.15.6, download approved), delete with confirmation.

### 2026-10-31 — us21-calendar-export (US21, #50)
**What changed:**
- New `routes/calendar.py` (standard library only): `CalendarEvent`, `next_occurrence()`, `escape_text()`, `fold_line()`, `build_ics()`, with a fixed `America/New_York` `VTIMEZONE`.
- `routes/planning.py`: `plan_calendar(plan, now, weekly=False)` builds the event and the page's button label and warning from `plan_result()`.
- New endpoint `GET /plans/<id>/calendar.ics` (`routes/views.py` `plan_calendar_ics`, `routes/urls.py`). `open_plan` now gets its result from `plan_calendar()`, so the stats are read once and the button and the file agree.
- Plan page (`routes/templates/routes/plan_detail.html`, `routes/static/routes/css/routes.css`): warning when there is no estimate, "Repeat every week" checkbox, and a button with the date.
- `docs/decisions.md` (US21 section) and High Level Design §17. No migration, no new dependency.

**Decisions made (also in `docs/decisions.md`):** New York wall-clock times with `TZID` and `VTIMEZONE`; next date whose start has not passed (start >= now, compared in UTC); event on the leave date; zero-length events when there is no estimate; reminders 15 min (1 h for arrival-only); stable UID with no personal data; optional weekly repeat.

**Tests:** `routes/tests/test_calendar.py` (47): date rules incl. the Nov 1 2026 DST change, folding/escaping, VTIMEZONE vs zoneinfo 2026–2030, events with and without data, privacy, endpoint, repeat, plan page. Full Django suite (441, 4 skipped) and all 48 Node tests pass; black and flake8 pass.

**Next step:** check the downloaded files by hand in Google Calendar and Apple Calendar (expect Google to ignore the reminders).

### 2026-10-31 — us19-cheaper-nearby (US19, #48)
**What changed:**
- New public endpoint `GET /api/routes/nearby?from=&to=&day=&hour=` (`routes/views.py` `nearby_api`, `routes/urls.py`), backed by `cheaper_nearby()` in `routes/planning.py` and `load_zone_neighbors()` (cached) in `zones/stats.py`. No new table, no new dependency.
- Map: "Cheaper pickup nearby" section in the trip summary (`zones/templates/zones/map.html`, `zones/static/zones/css/map.css`, new `routes/static/routes/js/nearby.js`). `filters.js`: `openSavedRoute` became `selectRoute(pickup, dropoff, unavailableMessage)` and also handles the new `taxiscope:select-route` event.
- `docs/decisions.md` (US19 section, plus an Open item on a minimum saving) and High Level Design §16.

**Decisions made (also in `docs/decisions.md`):** adjacent = shares a border (US18 file); any lower average fare counts, equal does not; both routes need `MIN_TRIP_COUNT`; destination never suggested; up to 3, biggest saving first, tie to the lower zone id; `neighbor_count` tells islands apart from "none cheaper"; same-zone trips show no suggestions.

**Tests:** `routes/tests/test_nearby.py` (24), `zones/tests/nearby.test.js` (13), `zones/tests/select_route.test.js` (3). Full Django suite (394, 4 skipped) and all 48 Node tests pass. black and flake8 pass.

**Next step:** ask the Product Owner about a minimum saving (Open in `decisions.md`). Check the section by hand on Integration once `develop` deploys.

### 2026-10-30 — us18-zone-neighbors (US18, #47)
**What changed:**
- `scripts/build_zone_neighbors.py` (shapely 2.1.2, not in `requirements.txt`) reads `zones/data/taxi_zones.geojson` and writes `zones/data/zone_neighbors.json`: 263 zones, 611 adjacent pairs. Zones with no neighbour are islands: 1, 46, 103, 104, 105, 199, 202.
- README: "Regenerate the adjacent zones". `docs/decisions.md`: adjacent zones section.

**Decisions made (also in `docs/decisions.md`):** adjacent zones instead of walking distance, because trips only record the zone; a shared border of at least 10 m counts, a touching corner or a river does not; shapely pinned to 2.1.2 and kept out of `requirements.txt`.

**Tests:** `zones/tests/test_zone_neighbors.py`: every zone covered, two-way, no self, spot checks (Midtown, JFK, Staten Island), nothing across a river; 4 rule tests on small squares skip when shapely isn't installed (as on Travis). Full suite passes; black and flake8 clean.

**Next step:** the story that suggests a cheaper pickup zone next to the rider's can read `zone_neighbors.json`.

### 2026-10-30 — us17-trip-plans (US17, #46)
**What changed:**
- `routes.TripPlan` model and migration `routes/migrations/0002_trip_plan.py` (user, name, pickup, dropoff, mode, day, time; CASCADE links; unique name per user).
- `POST /plans/save/` and the map's "Save this plan" form under both Leave by results (`routes/static/routes/js/save-plan.js`); guests get a sign-in link. `leave-by.js` and `cheapest.js` now send `taxiscope:plan-result` / `taxiscope:plan-cleared`.
- Pages: My plans (`/plans/`), open (`/plans/<id>/`, result recalculated with `routes.planning.plan_result`), edit day or time, delete. Header link "Plans".
- Docs: `docs/decisions.md` and the High Level Design (section 15).

**Decisions made:** see "save and manage Leave by plans" in `decisions.md` (store inputs only, quarter-hour rule only for Arrive by).

**Tests:** `routes/tests/test_trip_plans.py` (save, validation, ownership and 404s, recalculation, edit, delete, account deletion) and `zones/tests/save_plan.test.js`; `leave_by.test.js` updated for the new events. Full suite passes; black and flake8 clean.

**Next step:** US18 (adjacent zones) is independent.

### 2026-10-30 — us16-cheapest (US16, #45)
**What changed:**
- `routes/planning.py`: `cheapest_in_window()` compares the start hour and the next 2 hours (crossing midnight and Sunday→Monday), skips hours under `MIN_TRIP_COUNT`, picks the lowest average fare (earlier hour on a tie), and works out when to leave and the expected arrival.
- New public endpoint `GET /api/routes/cheapest?from=&to=&day=&start=HH:MM` (`routes/views.py`, `routes/urls.py`).
- Map: the Leave by panel now has two options, "Arrive by" (US15) and "Cheapest in the next 3 hours", with a Now button (New York time) or a custom day and start time in 15-minute steps. It lists the 3 hours with typical fares, highlights the cheapest and shows its journey time and expected arrival (`zones/templates/zones/map.html`, `routes/static/routes/js/cheapest.js`, `zones/static/zones/css/map.css`).
- Docs: `docs/decisions.md` and the High Level Design (section 14).

**Decisions made:** see "cheapest in the next 3 hours" in `decisions.md` (any-minute `start` for Now, tie rule, midnight wrap).

**Tests:** `routes/tests/test_cheapest.py` (rule, midnight and week wrap, sparse hours, validation, page) and `zones/tests/cheapest.test.js`. Full suite passes; black and flake8 clean.

**Next step:** US17 saves these plans; `cheapest.js` already sends a `taxiscope:plan-result` event for it.

### 2026-10-27 — setup/ci (Sprint 6 CI setup, not a story)
**What changed:**
- `requirements-dev.txt` (black, flake8, coverage, coveralls pinned on top of `requirements.txt`), `.flake8` (max-line-length 88, `E203` ignored), `.coveragerc` (measures the project's own code; omits venvs, migrations, tests, `manage.py`, `wsgi.py`, `asgi.py`, `scripts/`).
- Reformatted the whole codebase with black in its own commit (no behavior change — full suite passed before and after). Fixed the 5 remaining flake8 findings by hand: an unused import in `zones/admin.py`, and four lines over 88 characters split across variables/strings in `scripts/build_zone_shapes.py`, `taxiscope/settings.py`, `zones/importer/report.py`, `zones/tests/test_importer_download.py`.
- Added `.travis.yml`: Travis CI (`app.travis-ci.com`), `dist: jammy`, PostgreSQL 14 (the version bundled with that image — 16 needs `dist: noble`, not used here), `python 3.12`. Script: `black --check .`, `flake8`, `coverage run manage.py test`, `coverage report`, `node --test zones/tests/*.test.js`. `after_success` uploads to Coveralls tagged by branch. Email notification on failure only. No deploy step yet.
- Added `docs/ci.md` explaining the pipeline, the PostgreSQL version choice, the secrets used (CI-only dummy values, no real credentials), and what still needs manual setup in Travis's and Coveralls' own settings.
- `zones/tests/test_models.py`: added `__str__` tests for `Zone`, `ZoneHourStats`, and new create/read-back + `__str__` tests for `RouteHourStats` (previously untested at all). This closed the only coverage gap.
- README: Travis and Coveralls badges (develop and main), a "Development checks" section for running black/flake8/coverage/both test suites locally.
- `.gitignore`: ignore the local `.coverage` data file and `htmlcov/`.

**Decisions made (also in `docs/decisions.md`):** Travis CI + Coveralls (closes the "CI tooling" Open item); PostgreSQL 14 on Travis's `jammy` image; `.flake8`/`.coveragerc` scope; no enforced coverage threshold in CI (one-time 85%+ check per the course ask, not a gate).

**Tests:** `coverage run manage.py test`: 225 tests, OK, 100% coverage of the project's own code (`taxiscope/`, `zones/`, excluding tests/migrations/wsgi/asgi/manage.py/scripts — up from 99.31% with 3 untested lines before this session). `node --test zones/tests/*.test.js`: 7 tests, OK. `black --check .` and `flake8` both clean. Every CI command run locally in the order `.travis.yml` uses it, against the local `taxiscope-db` Postgres 16 container (Travis itself runs Postgres 14 on `jammy`, not verified by an actual Travis build yet).

**Known risk, flagged in `docs/ci.md`:** community reports describe PostgreSQL occasionally failing to auto-start on Travis's `jammy` image; if the first real build fails at the `services` step, try adding `group: previous` next to `dist: jammy`.

**CD added (same day, same branch):**
- Compared the source bundle running on production (`eb deploy --staged` from `c84c5d2`) with the repo. Committed its `Procfile` and `.ebextensions/01_static.config` unchanged, and added `STATIC_ROOT` to settings (`staticfiles/` was already in `.gitignore`).
- Replaced the bundle's `.platform/hooks/predeploy` migrate/collectstatic scripts with `.ebextensions/02_django.config` `container_commands` (migrate `leader_only`).
- Pinned `gunicorn==26.2.0` in `requirements.txt`.
- `.travis.yml` `deploy`: dpl v2 Elastic Beanstalk, `develop` → `Taxiscope-integration-env`, `main` → `taxiscope-env`, `wait_until_deployed`, cron builds skipped. `docs/ci.md` has a new "Continuous deployment" section. Decisions are in `docs/decisions.md` (closes the AWS hosting Open item for the app).
- Checked locally: black, flake8, 225 Django tests at 100% coverage, 7 Node tests, `collectstatic` with `DEBUG=False` (141 files into a temp dir), and gunicorn with `DEBUG=False` serving `/api/zones` (200). Travis's lint API reported no warnings. No real deploy has run from Travis yet.

**Next step:** PR `setup/ci` → `develop` is open, not merged. After it merges, check that the first Travis deploy to `Taxiscope-integration-env` succeeds: `01_migrate` must reach the database, so its security group must allow the integration instance security group. Only then open `develop` → `main`. Travis runs Python 3.12 but Elastic Beanstalk runs 3.14, and the project decision still says 3.12, so align them in a later change. Optionally add a GitHub branch-protection rule requiring the Travis check before merging.

### 2026-10-25 — docs/release-prep (release prep, not a story)
**What changed:**
- `docs/decisions.md`: the Product Owner (Shyam) confirmed the US7 best/worst ranking rule (fare and duration ranked separately) and the US5/US6 `MIN_TRIP_COUNT = 5` setting. Added a US9 note on why "no personal data collected" holds: OpenStreetMap tile requests and hosting access logs see visitor IPs, but the app itself stores none.
- `README.md`: documented how to run the JS tests (`node --test zones/tests/trip_summary.test.js`, `node --check` per JS file) next to `python manage.py test`.
- `taxiscope/settings.py`: added `GZipMiddleware` to `MIDDLEWARE` so the ~2.5 MB `/api/zones` response is compressed (the suggestion left open in the US1 #3 entry below). New `ZonesApiGZipTests` in `zones/tests/test_zones_api.py` proves gzip is applied when accepted and plain JSON otherwise.

**Decisions made (also in `decisions.md`):** US7's ranking rule and the `MIN_TRIP_COUNT` of 5 are now confirmed by the PO, not just proposed.

**Tests:** `manage.py test`: 221 tests, OK (219 + 2 new gzip tests). `node --test zones/tests/trip_summary.test.js`: 7 tests, OK.

**Next step:** PR into `develop` for teammate review.

### 2026-10-23 — US8 #10 (trip summary)
**What changed:**
- Combined fare range, typical duration, and US7 best/worst windows in one collapsible summary below pickup and dropoff in the selection panel. Removed the duplicate fare/duration lines, separate windows section, and floating summary.
- The summary uses `/api/routes` for fare and duration and `/api/routes/windows` for the selected day's cheapest, fastest, most expensive, and slowest hours. Pickup-only selection shows zone-wide fare and duration; best/worst rows appear after a dropoff is selected.
- The disclosure button collapses and reopens the summary. Zone changes refresh immediately; time changes refresh after a successful map update. Older responses are ignored, and insufficient data is distinguished from request errors. The empty status line and redundant day phrase were removed.

**Decisions made (also in `docs/decisions.md`):** US8 owns the single summary UI and reuses US5/US6 data and US7 rankings without changing either API contract or the ranking rule.

**Tests:** With `PYTHONUTF8=1`, the full Django suite passed (166 tests) after obsolete panel tests were removed. Four Node interaction tests, JavaScript syntax, and `git diff --check` passed. The local March–May 2026 database returned expected values for route 237 to 236 on Wednesday at 14:00: fare $7.70 / $14.44 / $58.25, duration 9.91 min, cheapest/fastest 03:00, most expensive 16:00, slowest 15:00. Browser visual review remains open.

**Next step:** The user reviews the UI at desktop and narrow widths and creates the consolidated local commit. Confirm US7's proposed ranking rule with the PO/team before remote submission.

### 2026-10-23 — US5 #7 (trip within one zone, follow-up)
**What changed:**
- `docs/stories/US5.md` refreshed from issue #7 (new developer task; issue reopened).
- `zones/templates/zones/map.html`, `zones/static/zones/css/map.css`: "Trip within this zone" button in the Dropoff row, hidden until a pickup is selected with no dropoff. Its CSS sets no `display`, so `hidden` still hides it.
- `zones/static/zones/js/filters.js`: `selectSameZone()`, `updateSameZoneOutline()` (dashed dropoff outline in its own pane, `sameZonePane`), a both-pickup-and-dropoff case in `styleZone`, "same zone" in `updateSelectionPanel`. `selectZone` rules unchanged.
- `zones/static/zones/js/fare.js`: the fare scope line reads "Trips within this zone" when the dropoff equals the pickup.
- No API change; `windows.js`, `heatmap.js` unchanged.

**Decisions made (also in `decisions.md`):** button rule, "same zone" label, "Trips within this zone" scope wording, look of the zone.

**Tests:** `zones/tests/test_same_zone_trip.py` (18: button, hidden by default, same-zone logic, outline, US2 rules unchanged, fare scope, CSS) and `test_from_equals_to_reads_that_route_row` in `test_windows_api.py`. `manage.py test`: 213 tests, OK. `node --check` on `filters.js` and `fare.js` passed.
- Browser check on the March–May 2026 data passed on every checklist item: button only with a pickup and no dropoff, "same zone" label, blue border with green dashes that stays on hover and on time changes, "Trips within this zone", panel values match `/api/routes?from=161&to=161&day=0&hour=8`, best/worst section appears, every way of clearing works, sparse zone shows "Not enough data", no console errors.

**Next step:** PR into `develop` (follow-up for #7).

### 2026-10-23 — US7 #9 (best and worst times)
**What changed:**
- `GET /api/routes/windows?from=&to=&day=` (`zones/stats.py` `route_windows()`, `zones/views.py`, `zones/urls.py`): ranks the day's hours by average fare and by average duration; best = cheapest and fastest hour, worst = most expensive and slowest. Same tables and `MIN_TRIP_COUNT` (5) as `/api/routes`; fewer than 2 qualifying hours gives `enough_data` false.
- `zones/static/zones/js/windows.js` (new), `zones/templates/zones/map.html`, `zones/static/zones/css/map.css`: "Best and worst times" section in the selection panel. Best rows green, worst rows red, with "Based on past trips (March–May 2026), not a guarantee." Reloads on zone or day change. Shown only once a pickup and a dropoff are both selected (team decision, 2026-10-23: the story is about a trip, and pickup-only results mix every destination).
- `docs/decisions.md`, `docs/design/High-Level-Design.md` (API row), `docs/stories/US7.md`.

**Decisions made (also in `decisions.md`):** fare and duration ranked separately, no combined score; one-hour windows; ties go to the earlier hour. **Proposed, to confirm with the PO** (the story's task "agree with the PO"). Agreed by the team: the section needs a dropoff.

**Tests:** `zones/tests/test_windows_api.py` (17: ranking, best/worst, ties, minimum, table choice, contract, 400s) and `zones/tests/test_windows_panel.py` (14: labels, distinct classes, historical note, needs a dropoff, JS events, stale guard, errors). `manage.py test`: 194 tests, OK (after merging `develop` with the US3 fix, PR #32).
- Real data, Upper East Side South -> North (237 -> 236), Wednesday: cheapest and fastest 3:00 ($11.08, 3.9 min), most expensive 16:00 ($15.85), slowest 15:00 (10.1 min). Monday: cheapest 6:00 ($11.69), most expensive 0:00 ($16.86), slowest 14:00 (9.3 min). All match `route_hour_stats` in psql. Arden Heights -> Midtown Monday shows "Not enough data". Pickup only: section hidden; adding a dropoff shows it; clearing the dropoff hides it.

**Known limitation:** below 1100 px wide, the US3 heatmap panel sits at a fixed `top: 380px` and covers the bottom of the now taller selection panel. Fine at laptop width (1440 px: side by side).

**Next step:** confirm the rule with the PO; update the wiki's HLD API row to match `docs/design/High-Level-Design.md`; PR into `develop`. US8 (trip summary) can reuse `/api/routes/windows`.

### 2026-10-23 — US3 #5 (heatmap error fix, review note on PR #29)
**What changed:**
- `zones/static/zones/js/heatmap.js`: the `.catch` in `loadHeatmap()` now calls `showHeatmap()`, so "Failed to load heatmap data" is visible. Before, the message went into the hidden panel and the user saw nothing (Aleena's review note on PR #29).
- `zones/tests/test_heatmap_js.py`: new, checks the `.catch` writes the message and shows the panel.

**Tests:** `manage.py test`: 163 tests, OK. Browser check: page loaded, database stopped (`docker stop taxiscope-db`), Midtown Center selected; the panel shows "Failed to load heatmap data".
- Real-data test of US3 done on the March–May 2026 database (Aleena on PR #29, and again here): heatmap, toggle, hover values, and striped no-data cells all work.

**Note:** an earlier local setup had a second Postgres container (`postgres-team5`) filled with made-up stats, which made the heatmap look wrong. Use only the real import (`import_trips`), never seeded data.

**Next step:** US3 waits only on the Integration deploy (AWS) and the PO demo. Next story: US7 #9 (best and worst times); the best/worst rule still needs the PO.

### 2026-10-23 — US6 #8 (trip duration)
**What changed:**
- `docs/stories/US6.md` refreshed with implementation notes.
- No new endpoint or API field: `/api/routes` already returned `avg_duration_min` and `enough_data` (US5 #7).
- `zones/static/zones/js/fare.js`: now writes both the fare line and the duration line (`#trip-duration`) from the same `/api/routes` response, in the same `enough_data` branch, guarded by the existing `fareSequence` staleness check.
- `zones/static/zones/js/filters.js`: removed `updatePickupStats()` and the `tripDuration` reference — it no longer reads duration from `/api/zones`. No other behavior changed (US2 selection, US4 filters, map styling untouched).
- `zones/templates/zones/map.html`: unchanged (the `#trip-duration` element already existed).

**Decisions made (also in `decisions.md`):** the duration line reads `/api/routes` (not `/api/zones`), and one file (`fare.js`) owns both the fare and duration lines from a single response so they can't disagree.

**Tests:** `zones/tests/test_fare_panel.py` updated — `FareJsTests` gained duration assertions (writes `avg_duration_min`/`trip-duration`, shares the `enough_data` branch and the `fareSequence` guard with the fare line); `FiltersJsFareTests` flipped to assert filters.js no longer writes the duration line. `manage.py test`: 161 tests, OK. `node --check` on both edited JS files passed.
- Manual check against the real March–May 2026 database (Django test client + direct `psycopg` queries, both matching exactly):
  - Busy route, 237 Upper East Side South -> 236 Upper East Side North, Wednesday 14:00: 1279 trips, 9.91 min (same cell checked for fare in US5).
  - Pickup only, 132 JFK Airport, Friday 17:00: 3453 trips, 55.49 min.
  - Thin cell, 132 JFK Airport -> 1 Newark Airport, Monday 16:00: 4 trips (`enough_data: false`); the underlying row has a real duration (78.96 min) that the UI correctly withholds as "Not enough data".
- Also checked over HTTP with `manage.py runserver`: the map page loads `trip-duration` and the script order (map.js, filters.js, fare.js, heatmap.js) is unchanged; `/api/routes` returns the same values as the DB.

**Next step:** open the PR into `develop`. After merging, `/api/zones`'s per-zone `avg_duration_min`/`fare_*` fields are no longer read by any frontend code (kept for the API contract per the US5 decision — not removed).

### 2026-10-22 — US5 #7 (fare range)
**What changed:**
- `docs/stories/US5.md` refreshed from issue #7.
- `MIN_TRIP_COUNT = 5` in `taxiscope/settings.py`.
- `GET /api/routes?from=&to=&day=&hour=`: `routes_api` in `zones/views.py`, query logic in `zones/stats.py` (`route_stats`, `unknown_zone_ids`).
- Selection panel: the fare line shows min/avg/max fare before tip from `/api/routes`, with an "all trips from this pickup zone" note when there is no dropoff (`zones/static/zones/js/fare.js`). `filters.js` no longer writes the fare line; it dispatches `taxiscope:time-changed`. The duration line is unchanged (US6).

**Decisions made (also in `decisions.md`):** minimum trip count 5 as one setting; the `/api/routes` response shape with `enough_data`; no fallback from route to zone stats; `from == to` allowed; unknown zone gives 400; `/api/zones` unchanged.

**Tests:** `test_routes_api.py`, `test_fare_panel.py`. `manage.py test`: 158 tests, OK. AC4 manual check: 4 cells matched (details below).
- AC4 check, March to May 2026 data: for each cell, the API values, the database row (psql) and an independent pandas recount of the raw Parquet files (same cleaning rules, written separately; fares in integer cents, average = cent sum / count rounded half up once) all match. The API values were taken in-process with Django's test client against the real database (the dev server was not reachable at the time); the displayed values were checked in the browser.
  - Busy route, 237 Upper East Side South -> 236 Upper East Side North, Wednesday 14:00: 1279 trips, fare $7.70 / $14.44 / $58.25, 9.91 min.
  - Pickup only, 132 JFK Airport, Friday 17:00: 3453 trips, fare $9.80 / $77.97 / $193.91, 55.49 min.
  - Sparse route, 132 JFK Airport -> 1 Newark Airport, Monday 16:00: 4 trips. The API returns `enough_data: false` with null stats and the UI shows "Not enough data" (the row holds $165.97 / $179.84 / $192.81, 78.96 min, matching pandas).
  - Exactly 5 trips, 132 JFK Airport -> 1 Newark Airport, Monday 12:00: 5 trips, fare $183.11 / $209.13 / $294.71, 60.92 min, shown.
- After pulling this change, hard-reload the browser (Cmd+Shift+R): a cached old `filters.js` mixes the old and new fare lines.

**Next step:** browser check on Integration, open the PR into `develop`, update the HLD wiki page. US6 can read `avg_duration_min` from the same response.
### 2026-10-19 — US2 #4 (select trip zones)
**What changed:**
- Replaced single-zone selection with two-zone selection: first click sets pickup (blue `#0057b8` border), second click sets dropoff (green `#00804a` border).
- Updated `zones/templates/zones/map.html`: the zone-stats aside is now a selection panel showing pickup and dropoff zone names, individual clear (×) buttons, fare range, duration, and a "Clear selection" button. Buttons are hidden by default via the `hidden` attribute.
- Updated `zones/static/zones/js/filters.js`: `pickupZoneId` and `dropoffZoneId` replace `selectedZoneId`. `selectZone()` handles the click state machine (first click=pickup, second=dropoff, click pickup again=clear all, click dropoff=clear dropoff, click third zone=change dropoff). `clearPickup()` and `clearDropoff()` handle button actions. A `taxiscope:zones-selected` custom event is dispatched so other components can react.
- Updated `zones/static/zones/css/map.css`: `.zone-selection` panel (was `.zone-stats`), pickup/dropoff label colors, `.clear-btn`, `.clear-all-btn` styles. Removed `pointer-events: none` so buttons are clickable.
- Updated `zones/tests/test_views.py`: added tests for pickup/dropoff elements and clear buttons.
- Added `zones/tests/test_zone_selection.py`: 25 tests covering template elements, default hidden state, JS function/variable presence, CSS classes, and custom event dispatch.

**Decisions made:** Pickup border is blue (`#0057b8`), dropoff border is green (`#00804a`). Clearing pickup also clears dropoff (a trip without a pickup is meaningless). Destination is optional as required by the acceptance criteria.

**Tests:** `manage.py test`: 119 tests, OK. JavaScript syntax check passed.

**Next step:**
- Push branch and open PR into `develop`.
- Verify UI behavior in a browser with real data (PostgreSQL with imported trips).

### 2026-10-19 — US4 #6 (time filters)
**What changed:**
- Added weekday and hour filters to the map; changes refresh the map statistics and selected-zone summary.
- Extended `GET /api/zones` with each zone's fare range and average duration.
- Updated the HLD and `decisions.md`.

**Decisions made (also in `decisions.md`):** filters default to the current NYC weekday and hour; selecting a zone shows its summary.

**Tests:** `manage.py check` and the JavaScript syntax check passed. Django tests could not run because PostgreSQL is not listening on `localhost:5432`.

**Next step:** 
- start PostgreSQL and run the Django tests.
- Open the PR for `us4-filter-time` into `develop`

### 2026-10-18 — US0a #20 (import_trips built)
**What changed:**
- `python manage.py import_trips --month YYYY-MM [--month ...] [--data-dir PATH]` in `zones/management/commands/import_trips.py`.
- `zones/importer/` package: `read.py` (Parquet and zone lookup, raw column names), `clean.py` (7 cleaning rules), `aggregate.py` (per-month partial totals merged across months, integer cents), `load.py` (zone upsert + stats DELETE/bulk insert in one transaction, then ANALYZE), `download.py` (urllib, `.part` then rename), `report.py`, `pipeline.py`.
- `zones/data/taxi_zone_lookup.csv` (TLC lookup, 265 zones).
- `requirements.txt`: pandas 3.0.6, pyarrow 26.0.0, numpy 2.5.4.
- README: "Import the trip data". HLD sections 4 and 9.4: one or more months (wiki still to update).
- Real run, March to May 2026 on local Postgres: 11,874,527 read, 11,244,605 kept (5.30% removed; 5.67% / 4.99% / 5.25% per month), 37,949 zone cells, 1,306,474 route cells, 265 zones. About 90 to 100 s and about 1.2 GB peak memory. A second run gave identical counts, trip sums, and fare/duration checksums.

**Decisions made (also in `decisions.md`, 2026-10-18 section):**
- Removed trips counted once, under the first rule they fail (fixed order). Zone IDs not in the lookup count as unknown. Missing values fail the rule that checks them.
- Money in integer cents; `fare_avg` rounded half up once when written. DELETE, not TRUNCATE. A repeated `--month` is an error. numpy pinned.

**Tests:** `manage.py test`: 79 tests, OK. One test per cleaning rule with boundary cases, aggregation exactness across months, load/replace/rollback, download without network, report, and the command end to end on tiny Parquet files.

**Next step:**
- Open the PR for `us0a-trip-import` into `develop`; update the HLD wiki page to match sections 4 and 9.4.
- No `payment_type` 6 trips exist in March to May 2026, so the voided rule removed 0 there (it is tested).
- Separate small PR (team decision): the explicit index on each stats table duplicates its unique constraint's index.
- Moving US0a to Done still needs the Integration deploy (waits on AWS). Peak memory (about 1.2 GB) means the import needs a machine with 2 GB or more.

### 2026-10-17 — US0a #20 (planning, no code yet)
**What changed:**
- Split US0 (#16) into US0a #20 (trip import and stats) and US0b #21 (zone shapes), as GitHub sub-issues.
- Added `docs/stories/US0a.md` and `docs/stories/US0b.md`; updated `docs/stories/README.md` and the stack and stories lines in `CLAUDE.md`.
- Analysed the January to August 2026 yellow taxi files with a one-off script (not committed) to choose the months, cleaning rules, and fare column.

**Decisions made (also in `decisions.md`):**
- Load March to May 2026; the import command takes one or more months.
- Fare statistics use fare before tip (`total_amount - tip_amount`).
- Cleaning rules, Flex Fare trips kept, zones 264/265 excluded from statistics.
- Every cell is stored; the minimum trip count is applied in the API (proposed 5, PO to confirm).
- Re-running the import replaces the statistics in one transaction.

**Tests:** none yet, no code this session.

**Next step:**
- Plan and build `import_trips` with Claude Code on branch `us0a-trip-import`: tests from the acceptance criteria first, then the code.
- Not blocked for coding. Moving US0a to Done needs the Integration deploy, which waits on AWS.

### 2026-10-16 — setup/django-scaffold (project setup, not a story)
**What changed:**
- Django project `taxiscope` + app `zones` scaffolded (Python 3.12 venv, Django 5.2.18).
- `requirements.txt` pinned: Django==5.2.18, django-environ==0.14.0, psycopg[binary]==3.3.6.
- Env-driven `taxiscope/settings.py` (django-environ, single `DATABASE_URL`); `.env.example` added, local `.env` created (gitignored).
- `.gitignore` added (`.venv/`, `.env`, caches, `*.sqlite3`, `staticfiles/`, top-level `/data/` and `*.parquet`, `.DS_Store`); previously-committed `.DS_Store` files untracked.
- Local Postgres 16 container `taxiscope-db` (port 5432) started; Django connection confirmed.
- Three tables added via `zones/models.py` + `zones/migrations/0001_initial.py`, matching the data model in CLAUDE.md/HLD: `Zone`, `ZoneHourStats`, `RouteHourStats`, with unique constraints and indexes on `(zone, day_of_week, hour)` and `(pickup_zone, dropoff_zone, day_of_week, hour)`. Ran `migrate`; verified the tables and constraints in `psql`.
- Map page added at `/`: `zones/templates/zones/map.html`, `zones/static/zones/js/map.js`, `zones/static/zones/css/map.css`, Leaflet 1.9.4 vendored into `zones/static/zones/vendor/leaflet/` (no CDN).
- Fixed OSM tile 403s: Django's default `Referrer-Policy: same-origin` was stripping the `Referer` header on cross-origin tile requests. Set `SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"` and added `referrerPolicy` to the Leaflet tile layer options.
- Tests added: `zones/tests/test_models.py` (Zone, ZoneHourStats save/read back), `zones/tests/test_views.py` (`GET /` returns 200 with `#map`).
- README: short "Run it locally" section.
- CLAUDE.md: added a `setup/*` branch-name exception for non-story work; documented the `day=` convention in the API section.

**Decisions made (also in `decisions.md`):**
- Project/app layout: one project `taxiscope`, one app `zones`.
- Python 3.12. Django 5.2 (LTS).
- Test runner: Django's built-in `manage.py test`, no pytest.
- `django-environ` with a single `DATABASE_URL`; `psycopg[binary]` (v3) as the driver.
- One env-driven `settings.py`, no settings split.
- Zone shapes file location: `zones/data/` (not covered by the `/data/` gitignore rule).
- Leaflet vendored into `zones/static/`, not loaded from a CDN.
- `day_of_week` convention: Monday=0 .. Sunday=6 (Python `weekday()` / pandas `dayofweek`), used in the DB columns and the API's `day=` parameter.
- Noted under Open/Risks: OpenStreetMap's public tile servers have a usage policy and aren't meant for heavy production use (one local 403 already); check before the sprint demo and be ready to switch tile providers.

**Tests:** `manage.py test` — 3 tests, OK. No CI configured yet (open item).

**Next step:**
- Split US0 (data import) into pieces of 3 points or less and start the first piece.
- Start US1 (#3, demand map): `GET /api/zones?day=&hour=` and wiring real zone data (shapes + stats) into the map page.
- Still open, needed soon: which AWS services host the app/DB (before first deploy), the minimum trip count for a window to show, the exact best/worst rule for travel windows, which TLC months to load first, and CI tooling.
- Nothing pushed yet; this branch (`setup/django-scaffold`) has not been opened as a PR.

### 2026-10-18 — us0b-zone-shapes (US0b, #21)
**What changed:**
- Downloaded the official TLC taxi zone shapefile (`https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip`, sha256 `f6d71191…5adf17`) outside the repo.
- Added `scripts/build_zone_shapes.py` (pyshp + pyproj). It reads the CRS from the `.prj` (found: NAD83 / New York Long Island (ftUS), EPSG:2263), converts to WGS84 [lon, lat], rounds to 6 decimals, does no simplification, checks that the LocationIDs are unique and exactly 1..263, then writes the file.
- Generated `zones/data/taxi_zones.geojson`: 263 features (240 Polygon, 23 MultiPolygon), properties `LocationID`, `zone`, `borough`, 2,275,317 bytes (2.17 MB). The ID check passed on the first run; the current shapefile no longer has the old duplicate IDs (56/57, 103/104/105).
- Added `zones/tests/test_zone_shapes.py` (SimpleTestCase, no DB or network): FeatureCollection shape, 263 unique IDs = 1..263, required properties and Polygon/MultiPolygon geometry, every coordinate inside an NYC lon/lat box.
- README: "Regenerate the zone shapes" section. `docs/decisions.md`: zone shapes section.
- pyshp 3.1.6 and pyproj 3.8.0 installed in the local `.venv` only. Not in `requirements.txt`.

**Decisions made (also in `decisions.md`):** shapefile source link, build tool and pinned versions, CRS read from `.prj`, output format and 6-decimal rounding, the 1..263 ID rule.

**Tests:** `manage.py test`, 7 tests, OK (3 existing + 4 new).

**Next step:**
- Acceptance criterion 3 (zones line up in Leaflet): **passed (2026-10-18).** The user checked it by eye on a throwaway Leaflet page (vendored Leaflet over OpenStreetMap, outside the repo). Zones line up with the streets at Central Park, the Manhattan edges, JFK, LaGuardia, Newark and Staten Island. Popups show the right ID, zone and borough. Mention this in the PR.
- US1 (#3): serve the shapes joined with `zone_hour_stats` from `GET /api/zones`. Load the file once at startup. At 2.2 MB, check the response size and consider gzip.
- Not pushed; the user does all the git.

### 2026-10-18 — us1-demand-map (US1, #3)
   **What changed:**
   - Added `GET /api/zones?day=&hour=` in `zones/views.py` and `zones/urls.py`. Returns all 263 zones as GeoJSON with `zone_id`, `name`, `borough`, `trip_count`. Defaults to the current NYC day and hour. Returns 400 for a bad day or hour.
   - Map page (`zones/static/zones/js/map.js`, `map.css`) colors zones by pickups in 5 groups, grey for no trips, with a legend and a hover box showing name, borough and pickups.

   **Decisions made (also in `decisions.md`):** default day/hour use NYC time; colors split zones into 5 equal-sized groups.

   **Tests:** new `zones/tests/test_zones_api.py`. `manage.py test`: 91 tests, OK.

   **Next step:** the response is about 2.5 MB; consider Django's `GZipMiddleware`. US4 (time filter) can reuse `/api/zones` with `day` and `hour`.

### 2026-10-19 — us3-demand-heatmap (US3, #5)
**What changed:**
- Added `GET /api/zones/:id/heatmap` endpoint returning 7x24 grid (trip_count, avg_duration_min per cell)
- Added heatmap panel (zones/templates/zones/map.html) with toggle between trip volume and avg duration
- Created heatmap.js: renders 7x24 grid, blue-to-red color scale, hover shows exact values, listens to zone-selected events
- Added heatmap CSS: responsive layout, hatched pattern for no-data cells
- All 4 acceptance criteria met: 7x24 display, metric toggle, hover values, no-data marking

**Tests:** 4 new heatmap API tests. Full suite: 123 tests, OK.

**Decisions made:** 
- Heatmap appears when pickup zone selected, hides when cleared
- Color scale: blue (low) to red (high) with intensity based on min/max normalization
- No-data cells use CSS repeating-linear-gradient hatched pattern
- Heatmap positioned on right side, moves below selection panel on mobile

**Next step:**
- ~~Manual test with real zone data~~ Done 2026-10-23 on the real March–May 2026 data (see the US3 heatmap error fix entry above).
- ~~Update progress.md and open PR~~ Done (PR #29, merged).
- Consider adding heatmap tests for UI behavior (future story)

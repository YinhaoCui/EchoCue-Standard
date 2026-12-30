# Changelog

## Unreleased

- Remove the dark edge around the panels, and let Listen buttons turn see-through with them. A thin outline keeps their text and icons readable.
- Fade Background blur in gradually. It used to jump to a full blur at 1% and barely change after that.
- Choose any open window or screen from the Capture button. The window in use is preselected.
- Drag Context outside the listening panels, and give it its own transparency. It stays in place when the listening panels move.
- Add Lock size to the Layout menu, and remove the visible resize grip and side bars. Edges and corners still resize.
- Open Listen at its saved panel sizes instead of jumping to them later.
- Show Cancel answers only while an answer is running, and numbered cancel buttons only when there are several.
- Offer the providers found on this computer: installed tools, LM Studio, and API providers with a saved key. Preferences → Model list shows or hides providers and individual models.
- Switch the model, effort and status as soon as the provider changes. The model ID field appears only for a custom model.
- List each Antigravity model once and choose its level with Reasoning effort. Automatic uses low for quick answers and high for reasoning and coding.
- Show the model lists read last time at once, then check them in the background.
- List usage only for providers that have been used.

## 1.0.10

- Always show the folder page in Setup, including when updating. Choosing another folder moves the app there and removes the old copy; settings and sessions are kept.
- When EchoCue Standard is open, Setup asks by name before closing it, instead of listing its bundled runtime as "Python".
- Show EchoCue Standard instead of Python in the taskbar menu, and make a pinned button start the app.

## 1.0.9

- Replace the Light, Dark and Classic styles with one interface: floating dark panels, one settings section at a time, and the transcript above the answer.
- Make the window transparent between and behind the panels, so transparency, background and blur settings take effect. Clicks between panels reach the window below.
- Search settings by name, option or description, in English or Chinese, from the top of the Settings sidebar.
- Number speakers separately for system audio and the microphone, each from 1. Transcript lines show their audio source, and the Chinese interface translates the label. Saved labels keep their numbers.
- Open session history, transcript editing, vocabulary and export inside the main window instead of separate windows. Exports are saved to the Downloads folder. Any transcript segment can now be edited, not only the latest.
- Show an input level meter while transcribing, and the Answer shortcut on its button.
- Apply background, transparency and color choices at once and hold them until the app confirms, so a busy moment no longer puts the old look back.
- Read the full model list when Models or Audio settings first open, once per provider and key, instead of only after Refresh models. An open list fills in when the result arrives.
- Keep the update buttons clear of the line below them.
- Remove the unused whisper.cpp batch transcription code and its packaging step.
- Give the Listen buttons, level meter and model badge a backing that grows with transparency, so they stay readable over a busy desktop.
- Make all three background choices visible on Listen, where they looked the same. Moving the transparency slider leaves opaque mode. The background choice is also kept when API keys are not remembered.

## 1.0.8

- Check GitHub for a newer release from Settings → Preferences → Updates, download it, and restart to install it. Checking at start-up is off by default.

## 1.0.7

- Keep following the newest transcript and answer after a visit to Settings, unless the reader had scrolled up.
- Make the context panel and the classic menus solid, so reading text no longer shows through them.
- Keep the listening toolbar on screen at the minimum window size, and stop the classic transparency slider sliding under its neighbours.
- Translate the remaining English tooltips and screen-reader names in the Chinese interface.
- Turn context preparation, speculative answers and transcript translation off by default for new settings; saved choices are kept.
- Keep a saved context file that cannot be read instead of overwriting it, and fix saving when switching between sessions.
- Clean up provider command-line processes, threads, temporary folders and tray icon resources on exit.
- Send only changed text to the page while an answer streams, and reuse provider connections after a cancelled request.

## 1.0.6

- Ask whether to minimize to the tray or quit when the window is closed, with an option to remember the answer (Settings → Window appearance → Close button). Alt+F4 and the taskbar's Close window follow the same setting; sign-out and shutdown still quit.
- Run one copy at a time: opening EchoCue again shows the running window instead of starting a second copy.

## 1.0.5

- Report shortcut conflicts while binding: a field says at once when its shortcut is the same as another action's or is already held by another program, and a saved shortcut that could not be registered is marked on its own field.
- Release the app's shortcuts while a shortcut field has focus, so a shortcut already in use can be pressed to record it instead of running its action.

## 1.0.4

- Keep seven controls on the listening bar (Pause, Answer, Capture, Type a question, Context, Pin, View, More). Languages, answer timing and full-screen capture move into More; text size and transparency into View. Pane headers become captions, copy appears on hover, and Stop shows only while an answer runs.
- Set shortcuts by pressing them: click a field and press the keys. A function key may be used on its own, and an empty field leaves that action without a shortcut.
- Default the transcript to 18px beside a 21px answer for new settings, show times as HH:MM, and use 32px settings controls on one form grid.
- Redesign the Light and Dark interface styles: neutral paper-and-ink colors, one filled action per screen, flat panels, and red reserved for "transcription is running". Dark replaces the Black Gold palette; Classic floating panels is unchanged apart from flatter controls.
- Show the transcript as a cue sheet: time in a margin column, speech shown as spoken (no Markdown), earlier lines stepped back, and only changed rows redrawn.
- Simplify settings: one title per page, no cards, no decorative heading icons or taglines; the status bar appears only when it has something to say.
- Remove about 950 lines of styles for retired themes and take radii, type sizes, weights and palette colors from shared tokens.
- Show live transcript drafts and streamed answer text sooner: worker events now reach the page in about 30 ms (median) instead of about 80 ms, and at most about 50 ms instead of about 150 ms.
- List each model once and in one order everywhere: effort variants run low to high, the newest version leads its family, and Claude Code aliases no longer duplicate their resolved model IDs.
- Write a local diagnostic log to `data/logs/` with API keys redacted, including uncaught errors.
- Store on/off, speculation, time-limit and output-limit options as language-neutral codes; older saved settings are converted when loaded.
- Route answers, caption translation and the speed test through one provider entry point, and run the answer pipeline in a standalone `AnswerRunner`.
- Load native audio packages only when capture starts.
- Add ruff and prettier checks to CI and format the code base.

## 1.0.3

- Synchronize the native topmost band after focus-style changes, repairing stale extended-style flags while avoiding repeated z-order writes after unpinning.

- Keep keyboard dropdown selection working when a completed focus scroll delivers its event after the menu opens; still close the menu when its owner actually moves.

- Remove the independent DLX service and Google Cloud Translation options, settings and bundled component; migrate previous selections to the matching built-in translator.
- Restore normal window activation when unpinned; refresh the focus policy when toggling pin and avoid repeated z-order changes after unpinning.

## 1.0.2

- Keep the text-question submit button accessible after resizing the editor; stabilize language-selection browser checks.

- Add built-in, key-free DeepL, Google and Microsoft caption translation, plus the official Google Cloud Translation option.
- Show revisable translations during speech, prioritize finalized text, and bound caption batching waits.
- Fix declarative English sentences incorrectly triggering question-only automatic answers and speculative generation.
- Preserve speculative answers when only caption or appearance settings change; still invalidate them when the actual request changes.
- Support editable text questions and screenshots of the monitor under the pointer.
- Include translation protocol licenses and measured latency reports; keep the independent DLX component optional.


## 1.0.1

- Replace the retired Midnight Studio preview with the integrated light and Black Gold Workbench, with answer tabs and reorganized settings.
- Add inline model diagnostics, image preview, caption model selection, and progressive bilingual captions with preserved source records.
- Improve listening layout, window resizing, and focus handling.
- Remove the obsolete standalone design prototype and screenshot-only browser test; retain behavioral regression coverage for Classic and both Workbench palettes.

## 1.0.0

- Start the 1.0.0 version series, following the previous date-based versions.
- Use English for the default README and provide a separate Chinese README.
- Rename the application, launcher, assets, internal identifiers, and portable packages to EchoCue.
- Include both README languages in portable packages.

## 2026.10.23.1

- Edit context and prompts directly in the context panel, with explicit apply/discard and protection against stale updates.
- Save, load and delete named prompt templates in local encrypted storage.
- Invalidate stale AI preparation and conversation memory when context changes.
- Reduce CI artifact retention to one day and upload portable bundles only for main-branch publishing.

## 2026.10.22.4

- Draw dropdown lists, the color picker and tooltips inside the page, and turn off the right-click menu and autofill lists, so no WebView2 popup window can show in a screen share (`app/web/popups.js`).

## 2026.10.22.3

- Drag handles are thin solid lines with no pale edge; the window keeps only the painted pixels.
- Stop the top toolbar shrinking past the width its buttons need, so collapsed icons never overlap.
- Add Settings > Preferences > Taskbar and Tray icon; add a system tray icon with a right-click settings menu (`app/tray_menu.py`).
- Answer about screenshots on every provider: Antigravity and Kiro read image files (Kiro on its V3 engine); text-only providers get Windows OCR text (`app/image_text.py`, `app/ocr_image.ps1`).
- Render the Live transcript and AI answer as Markdown, built as safe DOM nodes and updated incrementally (`app/web/markdown.js`).

## 2026.10.22.2

- Send live state to the web page as changes only. The page used to fetch the whole state, full transcript and answer included, about five times a second even when nothing changed. Now each read waits until something changes (up to 1 second), settings are sent only when they change, and the transcript and answer send only their changed tail. The page also edits the text in place instead of rebuilding it. See `app/state_feed.py`.

## 2026.10.22

- Save the Listen-page look (transparency, text sizes, panel sizes, colors, Bold text, Text outline and presets) on every exit, even when Remember keys is off. API keys still follow Remember keys.
- Add a Layout menu to the Listen toolbar: built-in presets (Default, Compact, Large text), up to five named presets of your own, the text and panel colors, Bold text, Text outline, and Reset layout.
- Move the color pickers off the toolbar and group the More menu into Window and Session. Only one toolbar menu opens at a time; clicking outside or pressing Esc closes it.
- Check every look value before applying any, so a preset applies whole or not at all.
- Add Playwright browser tests for the web page (`tests_ui/`, run with `tools/run_ui_tests.py`), and run them in CI in headless Edge.

## 2026.10.21.4

- Remove the old Tk interface from the code. The controller behind the web interface is now headless and keeps no state in widgets; only the small native dialogs still use Tk.
- Describe every answer provider once in `app/providers.py`; the rest of the app reads provider kind, model option, screenshot support and CLI transport from it.
- Split `app/audio_answer.py`: audio capture, API clients, sessions, settings and usage now live in their own modules.
- The Usage dialog now has the DeepSeek and Kimi balance buttons that were only on the old monitor panel.

## 2026.10.21.3

- Add Kiro (local kiro-cli login) as an answer provider, with its model catalog, reasoning effort, captions and speed test. Answers run with no tools, and each one-shot Kiro chat is deleted afterward. Screenshots are not sent to Kiro.
- Keep the English listening toolbar on one row: secondary buttons collapse to icons with tooltips on narrower windows.
- Add a corner grip to resize the frameless window.
- Resize the Context panel from its corner, and apply listening transparency to it and to the listening selects.
- Add A−/A+ text size controls (12–40 px) for the live transcript and the AI answer.
- Add text color and panel color pickers next to Transparency (double-click to reset).
- Add Bold text and Text outline switches to the More menu (both off by default). The outline uses the opposite brightness of the text and strengthens as panels become more see-through.
- Add drag bars between the toolbar, transcript and answer panels, and side grips that set each panel's width on its own (kept centered); arrow keys adjust them. Double-click a bar to reset heights, or a side grip to reset that panel's width. Sizes are saved.

## 2026.10.21.2

- Read Claude Code model aliases and resolved IDs from CLI initialization metadata instead of returning three hard-coded aliases. Catalog reads do not submit a generation turn.
- Replace filtered model autocomplete with an explicit model selector while retaining custom model IDs.
- Refresh model catalogs after switching providers and retry the latest API catalog request when another refresh is still running.

## 2026.10.21.1

- Allow dragging the context panel by its title bar, keep it within the viewport, and preserve text selection and close-button interaction.

## 2026.10.21

- Restore DWM alpha composition after disabling native accents, removing the gray host rectangle and opaque base behind translucent panels.
- Keep text and icons opaque while adjusting panel backgrounds; preserve antialiased panel edges inside the native clipping region.
- Add the multi-resolution blue waveform application icon to the EXE and desktop host.
- Label transcript and answer language selectors in the listening workspace and add independent Chinese + English modes.
- Keep source speech visible while bilingual captions are being translated or when translation fails.

## 2026.10.20

- Replace the main interface with a local HTML/CSS/JavaScript Floating Capsule workspace hosted by Python and WebView2.
- Consolidate settings and integrate the listening status into the answer panel.
- Add local icons, native toolbar dragging, and rounded panel clipping. Disable whole-window accent blur to avoid the rectangular gray surround.
- Preserve English/Chinese interfaces, independent content languages, full transcripts, concurrent answers and existing provider integrations.
- Restore audio-engine reconfiguration and canonical reasoning values across interface languages.
- Remove the legacy main-interface entry and fallback; retain backend/native-dialog dependencies.
- Package WebView dependencies and extend portable smoke checks. Personal settings, keys, sessions and diagnostics remain excluded.

The 2026.10.20 release notes describe installation and validation limitations.

## Earlier releases

See [dated release notes](docs/releases/) for earlier changes and validation records.

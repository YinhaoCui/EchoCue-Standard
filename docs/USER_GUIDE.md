# EchoCue user guide

See [Meeting assistance](MEETING_ASSISTANCE.md) for optional automatic answers, local speaker labels, duplicate echo suppression, answer refinement, encrypted scenes and meeting recaps.

## Start and prepare

For installation, run `EchoCue-Standard-<version>-Setup-x64.exe` and choose a folder. It installs for the current user, adds a Start-menu entry and offers a desktop shortcut. Uninstall from Windows Settings → Apps → Installed apps. If EchoCue Standard is open, Setup asks before closing it. Choosing a different folder when updating moves the app and removes the old copy. User data stays in `%LOCALAPPDATA%\EchoCue Standard` after upgrades and uninstall; existing source/portable data is not automatically imported. To migrate, close the app and copy your source or portable `data` folder into `%LOCALAPPDATA%\EchoCue Standard\data` on the same Windows account. The installer includes Python, dependencies and transcription models, and installs WebView2 online if missing.

Launch `EchoCue.exe` from the complete application folder. Source checkouts require dependency setup and launcher compilation first; see the [project README](../README.md). Select an answer provider, model, and supported reasoning options, then select audio devices and a transcription model independently.

Click **Prepare** to enter the listening workspace. With preparation enabled, reference material and history are sent in advance and count toward provider usage. Preparation failure does not prevent a later answer. The listening layout reserves more space for transcript and reply text; opening settings does not clear either pane or cancel tasks.

## Workspaces

Type in the search box above the section list to find a setting by its English or Chinese name, its options or its description; press Esc or pick a section to leave the results. Settings groups model, audio, context and preferences controls in one page. Prepare enters the listening page without clearing the session. Drag an empty area of the top capsule to move the window. Use Settings to return to configuration. Every tool opens inside the main window; only choosing files to import uses the Windows file dialog.

In Listen, use the 1–99 Transparency slider or numeric field to adjust panel backgrounds; larger values are more transparent and text stays opaque. Context opens personal notes, reference text, analysis and screenshot previews without leaving Listen. Drag Context by its title to place it anywhere on the screen, outside the listening panels too; it stays there when you move the listening panels. **Context transparency** in the Layout menu makes only that panel see-through. **Lock size** in the same menu stops the window edges and panel borders from being dragged; it starts off.

Background choices in Preferences are translucent color, frosted surface and opaque. On Listen, frosted follows the Transparency slider, translucent shows more of the desktop at the same setting, and opaque ignores the slider until you move it, which switches back to frosted. Frosted surface is a tint. **Background blur**, in Preferences and the Layout menu, blurs the desktop behind the panels; 0 turns it off.

Resize the window from any outer edge or corner. Drag a panel's left or right grip to change its width, and the horizontal bars to change panel heights; arrow keys work on a focused bar and double-click resets it.

The buttons at the bottom of the Settings sidebar open **Shortcuts**, **Model speed test** and **Check APIs** in place. With two or more answers, tabs above the text show one answer or all of them.

## Live transcription

The local choices are English Zipformer, Chinese Zipformer, and bilingual Paraformer. The mixed-language option is the saved default when no preference exists. The app preloads the selected engine and keeps it resident. System audio and microphone input have independent recognition states; use headphones to reduce duplicate capture.

Speech appears as provisional text that may change, followed by finalized segments after a pause. Pause presets are 0.35, 0.65, and 1.0 seconds. Shorter pauses can create more segments. Model loading, noise, speech patterns, and CPU load affect latency and accuracy.

Switching transcription models finalizes the old stream before processing new input and preserves previous text. Audio arriving during model loading is queued. Queue duration and processing-wait metrics are not the complete speech-to-caption latency.

Selecting an older transcript stops the display from following live text while capture continues. Return to the full live transcript to resume that view. When reading earlier lines, incoming text does not force the scroll position to the bottom. Transcript headers are grouped by audio source rather than repeated for each consecutive segment from the same source.

## Answer tasks

Click **Answer** or press **Ctrl + Alt + Space**. Each task captures the relevant audio boundary, waits for that transcription to finalize, and creates an independent context snapshot. Listening continues. Repeated requests do not cancel earlier answers.

Replies stream as body text arrives in the answer panel. Active answers have individual cancel controls. Use Copy to copy the displayed output or Answer again to submit the current transcript using the current settings; another request may consume additional usage.

Select an existing transcript and request another answer with a different model without running speech recognition again. Completed history is retained without a fixed six-turn or time cutoff. Concurrent tasks include the context available when their snapshots are made, not future output from other running tasks.

The app does not impose a fixed conversation-length cutoff. Provider context windows, output limits, available memory, and file parsers still impose practical limits. Incomplete streams preserve received text and are marked accordingly. Continuing an answer creates another task rather than silently replacing the original.

## Context and screenshots

**Built-in scenarios** is available in Settings → Context and the listening Context drawer. Choose General, Coding, Interview, Translate, Meeting, Learning or Writing, then select **Use preset**. This loads an editable prompt draft; existing text requires confirmation before replacement. Select **Apply changes** to use it in future requests. Answering also applies pending context drafts through the existing workflow. Running tasks keep their original instructions. You can edit the prompt and save it in your local encrypted template library.

The presets guide response structure: coding emphasizes concrete code and verification limits; interview avoids invented personal experience; translation preserves meaning and formatting; meetings separate decisions from proposals and identify unspecified owners; learning explains progressively; writing preserves the author's facts and voice. Presets follow the selected answer language. They do not change providers or grant additional model capabilities.

Add personal notes or supported documents in the context workspace. Analyze them before answering when useful; analysis is a model request and consumes usage. Editing a transcript changes future context, not already generated answers. Temporary transcription drafts are not duplicated in finalized context.

To attach a screenshot, select Capture and pick any screen or open window from the list. The window you were just using is listed first and preselected. A window is captured even when others cover it; minimized windows are not listed. A screen is captured as it looks at that moment, including EchoCue Standard if it is on that screen. Capture screen in the More menu waits 3 seconds and takes the monitor under the pointer, which leaves time to open a popup. Inspect the image and remove blank or protected captures. Screenshot support depends on the selected provider and vision model; an unsupported channel reports the limitation instead of silently dropping the image.

Screenshots can be included in preparation, analysis, or answer requests. Stored context and session attachments use local encryption. Temporary image files may remain after abnormal process termination.

## Sessions and editing

The session tools provide recovery, transcript editing, terminology, search, and export. Changed session data is encrypted with Windows DPAPI and saved approximately every five seconds to `data/sessions.sqlite3`. A crash can lose the final unsaved interval. Raw audio is not included in saved sessions.

Stop listening and finish or cancel active answers before restoring a session. Restoration creates a separate session; incomplete tasks remain interrupted with their existing text and are not automatically resubmitted. Provisional transcript drafts remain distinct from finalized records.

Terminology entries can be reference words or exact replacement rules in the form `recognized phrase => preferred phrase`. This does not re-recognize audio and can produce inappropriate replacements; review results. Markdown and JSON exports are plaintext, and JSON may include saved reference material.

## Models and reasoning

Provider lists show what this computer can use: installed local tools, LM Studio, and API providers with a saved key. The scan at start only looks for files, keys and the local LM Studio port; it does not check sign-in and sends no model request. Under **Preferences → Model list**, turn any provider on to set it up or off to hide it, and open one to choose which of its models the pickers offer. The provider and model in use always stay listed. Usage lists only providers you have used.

Refresh the provider's model directory, choose a listed model, or enter a compatible ID. A blank CLI model selection uses that CLI's default; API providers require a model ID. New settings affect new tasks; existing tasks keep their starting configuration.

A successful API refresh replaces built-in presets, including when the server returns no models. The selector retains chat-compatible entries; existing category descriptions only order and describe returned models. On failure, the last successful catalog for the same key and service address stays available, or unverified presets are shown if no catalog has been fetched. Catalogs are cached for this run only, and their source is shown beside the selector. LM Studio has no built-in model IDs. A saved or manually entered model remains selected even if the catalog no longer lists it, with an explicit label; it is not automatically replaced. Catalog visibility does not establish generation access. Claude Code's speed-test selector also reads the CLI catalog instead of always loading fixed aliases.

Reasoning effort and the reasoning toggle use verified model-specific capabilities. Some models always reason and cannot truly disable it. Unknown model capabilities retain service defaults rather than sending guessed parameters.

Antigravity uses its local CLI account, independently of Gemini API credit. An IDE login does not necessarily authenticate the CLI. Claude Code follows its configured authentication and billing method. LM Studio needs a running local server. DeepSeek uses API requests, not automated private website endpoints.

## Usage and balances

Local records include provider-reported input, output, reasoning, cached, and total tokens, including tests and preparation. Repeated cumulative stream reports are not repeatedly added. Missing usage after errors or cancellation remains unknown. These records do not contain prompts or keys and are not a complete account-wide bill.

Codex quota queries and supported DeepSeek/Kimi balance queries are separate from local token counts. Balance queries are manual and apply to the current key, while local totals can span different keys. Qwen's official usage page provides account-level information that the app cannot infer from partial token records.

## Speed tests

The model speed-test window has its own provider, model, effort, and answer-mode selection. It uses a fixed Python task: implement an O(n) `unique_in_order(items)` function that preserves order and does not modify the input, with assertions for empty input, duplicates, and negative numbers. Personal context and transcripts are excluded.

Results show first body text, completion time, average characters per second, reported output tokens, and status. Reasoning text does not count as the first answer body. Average speed includes waiting and is not pure decoding throughput. The app does not execute generated code or automatically establish correctness. A test can time out after 120 seconds; canceling it does not cancel ordinary answer tasks.

Task cards distinguish dispatch, transcription wait, context preparation, model first text, receipt, first display, UI queueing, and completion. First-display timing is an application measurement, not a physical screen measurement. Speculation may shorten the wait after a keypress while still consuming earlier model computation. No subsecond guarantee is made.

## Updates

Open **Settings → Preferences → Updates** and select **Check for updates**. When a newer release exists, the same button downloads it and then restarts the app to install it. Pause transcription and let running answers finish first. **Check when the app starts** is off by default; it only looks for a release and never downloads one.

- **Installed with Setup:** the new Setup program runs with its own progress window, then the app opens again.
- **Portable folder:** the new files are unpacked beside the app and swapped in after it exits. `_internal/data` and `_internal/work` stay as they are. If a file is locked, the old version is put back. Close every copy opened from the same folder first.
- **Source checkout:** a clean `main` branch is fast-forwarded. A checkout with local changes, another branch, or changed dependencies is left for you to update with git.

A download is used only if it matches the SHA-256 checksum GitHub publishes for it.
If an update does not finish, the Updates group says so at the next start; the reason is in `work/updates/update.log`.

## Window controls

Open **Settings → Shortcuts** to edit all six global shortcuts, restore their defaults, and save/apply them. The Listen menu and workspace rail open this same section. Invalid or duplicate combinations retain your edits for correction and leave the current bindings unchanged. Registration status is shown in the page; a combination occupied by another application must be changed. Reset loads a draft and only takes effect after Save and apply. The editor does not open a separate native window.



English is the default interface language. Chinese remains available from the language selector. Language changes preserve settings, active tasks, transcription language, and existing content.

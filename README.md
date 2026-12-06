# N501 Verse

> Every word, on the beat — word-synced lyrics in your Omarchy bar.

N501 Verse fills the current lyric word by word, right in the Omarchy bar. It finds synced lyrics on its own — your local `.lrc` files first, then AMLL TTML DB, NetEase, BiniLyrics, LRCLIB, Kugou and Unison — follows any MPRIS player, and recolors itself with every Omarchy theme.

![The N501 Verse bar filling lyrics word by word while the Omarchy theme changes](bar-demo.gif)

https://github.com/user-attachments/assets/ecb676f9-04f2-4a07-8469-97a4b4d4ffdd

Real bar renders (no mockups) cycling six stock Omarchy themes. The swatches are the three colours the plugin takes from each theme: bar background, text, and the accent for the active word.

## At a glance

- 🎤 **Word by word** — the active word fills with your theme's accent; sung words stay bright, upcoming ones dim.
- 🔎 **Finds lyrics on its own** — local `.lrc` and embedded tags first, then six community sources queried at once; each step is shown live.
- 🎨 **Every theme** — bar, panel and fill take their colours from the active Omarchy theme, light or dark.
- 🎬 **Every part of a song** — intro and interlude countdowns, pause, afterglow outro, long lines split to fit.
- 🎧 **Any MPRIS player** — whatever Omarchy's media service follows: Spotify, browsers, mpv, VLC and others.
- ✅ **Honest timing** — word sync only when the lyrics really carry word timing; otherwise it says *Line sync*.
- 📴 **Nothing else to install** — the resolver ships inside the plugin, runs on the system Python, and works offline from local files and cache.

![N501 Verse: the same lyric line rendered by the real widget in the tokyo-night, gruvbox and catppuccin-latte themes](preview.png)

## Install

```bash
omarchy plugin add https://github.com/Nombah501/n501-verse.git --enable --yes
omarchy bar move n501.karaoke --section left --index 999
```

The first command installs and enables the plugin. The second places the widget last in the left section of the bar (the index is clamped to the section length); move it anywhere you like afterwards.

The plugin keeps the technical ID `n501.karaoke` for stable configuration while presenting the product as **N501 Verse**.

### Update or remove

```bash
omarchy plugin update n501.karaoke --yes
omarchy plugin remove n501.karaoke --yes
```

Updates keep the widget where you put it.

The plugin runs inside `omarchy-shell` as unsandboxed QML/Python code. Review the source before enabling it.

## Requirements

- Omarchy with third-party plugin support.
- An active media player exposed through Omarchy's selected media service.
- The system `/usr/bin/python3`.
- Optional: `python-mutagen` to read lyrics embedded in audio tags. Sidecar `.lrc` files work without it. On Omarchy (Arch): `sudo pacman -S python-mutagen`.

No separate `playerctl` reader, player-specific integration, credentials, or other lyrics application are required.

## How it finds lyrics

```mermaid
flowchart LR
  A[Local lyrics<br/>.lrc sidecar · audio tags] -->|no timed lyrics| B[Saved correction]
  B -->|empty| C[Lyrics cache]
  C -->|empty| D{Network<br/>Auto?}
  D -->|yes| E[AMLL · NetEase · BiniLyrics<br/>LRCLIB · Kugou · Unison<br/>queried in parallel]
  E --> F[Ranking]
  D -->|Offline| G[Not found]
  A -->|timed| H((Lyrics))
  A -.->|Unsynced if nothing timed| H
  B -->|found| H
  C -->|found| H
  F --> H
```

Timed local lyrics resolve immediately. Untimed text from a local `.lrc` sidecar or embedded tags is shown as **Unsynced** if no timed result exists: in Auto mode Resolution continues through saved corrections, the Lyrics Cache and enabled providers so a timed result can win; with network off the local text remains available. A matching automatic Lyrics Cache hit (including Unsynced or Instrumental) resolves without another network lookup; timed cache entries outrank untimed ones. Refresh skips automatic cache and rechecks providers. The bar shows each Resolution Step while it works; the panel lists every source's outcome.

Among network results with the same match confidence, fully word-timed lyrics win over line-timed ones, even when the line-timed title is a closer match; within the same timing, the closer title and duration win, and remaining ties go to the source order AMLL, NetEase, BiniLyrics, LRCLIB, Kugou, Unison. A higher-confidence match always wins. Once a source earlier in that order has returned a confident fully word-timed match, the later sources still running are cancelled.

![The panel listing the lookup steps: Local lyrics, Saved correction and Lyrics Cache empty, NetEase found, then Ranking](media/lookup.gif)

A real lookup of a track with no local lyrics, captured at real speed in the gruvbox theme.

### Automatic resolution, step by step

Automatic resolution runs whenever the tracked song changes, and again on Refresh or retry. Each run walks these steps in order; the panel's **Details** view lists the outcome of every step:

1. **Local lyrics.** A sidecar `.lrc` next to a local audio file wins first, then lyrics embedded in the audio tags (`python-mutagen`). Local lyrics with timestamps finish resolution immediately — no cache lookup, no network. Untimed local text is only a fallback: resolution continues so a timed result can replace it, and the untimed text is shown (as **Unsynced**) only if nothing timed is found anywhere. Streaming playback has no local file and skips this step.
2. **Saved correction.** If you pinned a result in Manual Search (below), its manual cache entry is returned here. A saved correction outranks the automatic cache and providers, and works offline.
3. **Lyrics Cache.** Manual entries are checked first, then automatic entries. A timed hit returns without any network lookup. An untimed or Instrumental cache hit also returns immediately, unless untimed local lyrics exist — then the search continues for something timed. Refresh skips automatic entries (manual pins still apply) and repeats the network steps.
4. **Network** (Auto mode only). All enabled providers — AMLL, NetEase, BiniLyrics, LRCLIB, Kugou, Unison — are queried **in parallel** using only the track's title, artist, album and duration; only that metadata leaves the machine (see Privacy). Each provider gets up to 8 seconds within a 25-second overall deadline; providers that time out, fail, or return only matches the evidence scorer rates `none` are passed over. Turning a provider off excludes it here, and with Network = Offline this step is skipped entirely.
5. **Ranking.** Remaining candidates are ordered by: timed results before Unsynced before Instrumental; higher match confidence (`high` before `medium`; `none` is discarded); fully word-timed before line-timed; closer title/artist/album similarity; closer duration; and finally the source order AMLL, NetEase, BiniLyrics, LRCLIB, Kugou, Unison. As soon as an earlier source has returned a high-confidence, fully word-timed result and every earlier source has finished, later still-running queries are cancelled. The winner is written to the automatic Lyrics Cache when its confidence is `high`; a `medium`-confidence winner is shown but re-queried next time.
6. **Fallbacks.** If no timed result exists, the best untimed text wins (local first, then cached or provider untimed), then an Instrumental result, then Not found — or a provider error when every source failed.

### Manual Search

Found the wrong song, or no timed lyrics? Open Manual Search with the panel's **Search** button, by middle-clicking the bar widget, or by pressing `/` in the panel. The title/artist/album fields start from the current track and can be edited — only this metadata is sent to the chosen provider.

- Search queries **one provider at a time**; cycle with the provider button between NetEase, LRCLIB and Kugou (the three providers that support search; 20-second timeout). Manual Search is unavailable while Network = Offline.
- Up to 10 results are listed: timed results first, untimed ones below, marked `unsynced`. Selecting a result fetches that exact song and pins it — stored as a manual cache entry plus a saved correction for this track's identity, so later plays return it at step 2 above, including offline, instead of repeating automatic resolution. Pinning an untimed result likewise stays available offline and takes precedence over automatic results.
- **Forget** (in the panel's **⋯** menu) removes the pin and returns the track to automatic resolution. If a pinned manual entry is ever evicted from the cache, Auto mode re-queries the pinned provider for the exact song id before falling back to ordinary resolution.

## Timing you can trust

The panel badge says which timing the lyrics actually carry:

| Badge | Meaning |
| --- | --- |
| **Word sync** | Every line has word timing; the fill moves within the line. |
| **Line sync** | Line timestamps only; the whole line lights up at once. |
| **Word + line** | Some lines have word timing, others only line timing. |
| **Unsynced** | Only untimed text exists anywhere (LRCLIB plain lyrics, untimed tags or `.lrc`). The panel shows it statically; the bar keeps the track title. Nothing is highlighted, scrolled, sought or offset. |

"Synchronized lyrics" from a provider does not guarantee word timing, and N501 Verse never invents it. If a track is out of step, `[` and `]` shift its lyrics by 100 ms; the offset is remembered for those lyrics.

LRCLIB may identify an **Instrumental Track** with no lyrics. This is a ready result, not a failed Resolution: timed lyrics from any source win first, then Unsynced text, then the Instrumental Track result. The bar marks the title "Instrumental"; the panel shows a dedicated empty state with Manual Search still available. It has no lyric seeking or Timing Offset. The result is saved in the automatic Lyrics Cache and removed by Clear cache.

## What the bar shows

| | |
| --- | --- |
| ![Word sync: the active word fills with the gruvbox accent](media/word-sync.gif) | **Word sync.** The active word fills with the theme accent; sung words stay bright, upcoming words dim. A small accent mark flashes once when the first word-timed line of a track starts. |
| ![A long line split into two parts in the Compact bar](media/segments.gif) | **Long lines.** A line wider than the bar is shown in parts, split at punctuation, at the longest pause between words, or at the most balanced point. The panel wraps it instead. |
| ![Intro: a progress trace, then a three-dot countdown with the first line dimmed](media/intro.gif) | **Intro and interludes.** Before the first line and in gaps of 3 seconds or more, a trace runs, then a three-dot countdown with the next line shown dimmed. |
| ![Pause: the bar freezes at half opacity with a pause mark, then resumes](media/pause.gif) | **Pause.** The bar freezes at half opacity with a ⏸ mark and picks up exactly where it stopped. |
| ![Outro: the last line fades into an accent afterglow](media/outro.gif) | **Outro.** After the last line the lyric fades into a short afterglow, then a static mark. **No lyrics or an error** settles into the same mark with a short reason. |

Clips: "Heart On Redial" (CC BY 3.0, see Credits) with a local word-timed `.lrc`, one Omarchy theme per clip.

## The Stage

![The Stage card in the bottom-right corner over a fullscreen window: the line "While I practice my hello, hello" fills word by word, the next line "Then I fake casual indifference" dimmed below it](media/stage.png)

Choose **Stage** from the panel's **⋯** menu, or run `omarchy-shell n501.karaoke stage`, to open a small, rounded corner card on the focused monitor. It sits above fullscreen video and games without dimming the screen, leaves the bar clear, and passes clicks and typing through to windows underneath. The current line fills with the song (word by word for Word Sync, as a whole for Line Sync); its translation appears below when Translations is on, and the next timed line is dimmed. Long lines wrap to at most two rows. Intro and Interlude show a progress trace and draining three-dot countdown. Timing Offset and Pause work as in the bar; Motion off keeps word fill but removes lyric transitions.

Without timed lyrics—including Unsynced, an Instrumental Track, an unresolved track or no player—the card hides while Stage stays open. It returns automatically when timed lyrics are available. Run the same command again to close Stage; stopping or losing the player does not close it.

## The panel

![The N501 Verse panel: track header with the Word sync badge and progress, Refresh, Search, timing offset and menu, and the lyric list with the active line filling](media/panel.png)

Left-click the widget to open it: the whole lyric sheet with the active line highlighted and filling, the timing badge, **Refresh**, **Search**, the timing offset (`−` / `+`), and **⋯** for Details, Clear cache and more. Click a line to seek there.

## Controls

| Input | Action |
| --- | --- |
| Left click | Open or close the panel |
| Right click | Retry an error, or refresh the current document |
| Middle click | Open manual search |
| `Esc` | Close the panel |
| `Tab` / `Backtab` | Switch panel sections |
| `↑` / `↓`, `j` / `k` | Move the active cursor |
| `Enter` / `Space` | Activate the selected item |
| `f` | Toggle follow mode |
| `[` / `]` | Move lyrics earlier or later by 100 ms |
| `r` | Retry an error, or refresh ready lyrics |
| `/` | Open manual search |
| `b` | Return from search to lyrics |

### Keyboard shortcut and Omarchy menu

Add these lines to `~/.config/hypr/bindings.lua` to toggle the panel and the Stage (change the keys if they are already in use):

```lua
o.bind("SUPER + ALT + L", "N501 Verse lyrics", "omarchy-shell n501.karaoke toggle")
o.bind("SUPER + ALT + Y", "N501 Verse Stage", "omarchy-shell n501.karaoke stage")
```

Add these entries inside `~/.config/omarchy/extensions/omarchy-menu.jsonc`:

```jsonc
"personal.lyrics": {"label":"N501 Verse"},
"personal.lyrics.panel": {"label":"Open lyrics panel","action":"omarchy-shell n501.karaoke open"},
"personal.lyrics.search": {"label":"Manual Search","action":"omarchy-shell n501.karaoke search"},
"personal.lyrics.stage": {"label":"Stage","action":"omarchy-shell n501.karaoke stage"}
```

The IPC target is `n501.karaoke`. `omarchy-shell n501.karaoke toggle` opens or closes the lyric panel; `open` shows it, `search` opens it in Manual Search with the query focused, and `stage` opens or closes the Stage and remembers that choice across shell restarts (via menu, IPC, or key binding). These commands require the running shell to have the plugin widget loaded. `omarchy-shell shell toggle n501.karaoke` toggles the Stage without remembering the choice across shell restarts.

## Settings

- **Bar size** — Compact, Standard, or Expanded.
- **Stage position** — Bottom right (default), Bottom left, Top right, Top left, or Bottom centre. Moves the open Stage card without closing it; top positions sit below the bar.
- **Lyrics size** — Small, Normal (default), or Large for lyric and translation lines in the panel only; the bar stays the same size.
- **Network** — Auto or Offline.
- **Netease** — experimental community source; word timing depends on availability.
- **LRCLIB** — free community source; ordinary results are line-timed.
- **Kugou** — experimental community source; word timing depends on availability.
- **AMLL TTML DB** — community word-by-word TTML, looked up through the matching NetEase song (contacts NetEase search and GitHub).
- **BiniLyrics** — community TTML; word or line timing depending on the entry.
- **Unison** — Better Lyrics community-synced lyrics (TTML or LRC); entry quality varies.
- **Translations** — show or hide translation lines; Off also prevents DeepL requests.
- **Translation track** — Off by default. DeepL mode first uses a complete provider translation explicitly labelled in your target language; otherwise it sends the selected provider's full lyric lines to DeepL automatically in Auto mode, using your own API key. This is a separate opt-in from showing a translation.
- **Translation target language** — English, Russian (default), simplified Chinese, or traditional Chinese. The original words and their timing stay unchanged. Traditional Chinese prefers a provider translation explicitly labelled `zh-Hant`; otherwise the DeepL path asks for simplified Chinese and converts the result with the local script table.
- **Lyrics script** — Auto (default), Traditional, or Simplified. Converts the main lyric text itself, in the bar, panel and Stage, without changing timestamps or word spans: Traditional turns Simplified lines into Traditional, Simplified turns Traditional lines into Simplified, and lines already in the other script or in another language are left untouched. The conversion is local, uses the plugin's built-in single-character OpenCC-derived table (best-effort for one-to-many forms), and never contacts DeepL or any provider.

![Translation settings panel showing Lyrics script: Traditional and Target: Chinese (traditional)](media/lyrics-script-settings.png)

![The same panel with Lyrics script Auto (original Simplified lines) and Traditional (converted locally); the English line is unchanged in both](media/script-conversion.png)

- **Motion** — animate waves, the countdown, and the search shimmer. With motion off, states are shown statically; timestamp progress and word fill remain.

Provider availability, timing, rights, and correctness are not guaranteed. Network and cache documents are for personal display; lyric rights remain with their respective owners.

### Optional DeepL translation

Obtain an API key from [DeepL's API key page](https://www.deepl.com/your-account/keys). On the machine running Omarchy, store it without putting it in command arguments or shell history:

```bash
helper="$HOME/.config/omarchy/plugins/n501.karaoke/bin/karaoke-lyrics"
read -rs -p "DeepL API key: " key; printf '\n'
printf '%s\n' "$key" | "$helper" deepl-key set
unset key
"$helper" deepl-key status
```

Click the karaoke bar widget to open its panel, then click **Translation settings** at the top (also available while loading, searching, or Not found). **Translation mode: Off** opens the privacy notice; only **Enable DeepL** confirms and saves the opt-in. **Target** cycles English → Russian → Chinese (simplified) → Chinese (traditional); **Lyrics script** cycles Auto → Traditional → Simplified; **Translations** controls visibility and **Network** switches Auto/Offline independently. Closing the panel or cancelling the notice never enables DeepL. These controls save to the existing widget entry and preserve its other settings; no host schema editor is required.

A complete matching provider track takes priority over generated cache and DeepL: it needs no key or translation request and works when the lyrics document is cached in Offline mode. TTML translations retain their own explicit `xml:lang` labels through the lyrics cache; the original song's language is never used to label them. Missing, unlabelled, mismatched or incomplete provider translations follow the generated-cache/DeepL fallback. Bare `zh` does not prove simplified Chinese; `zh-Hant` is not a match for `zh-Hans`.

Turn the mode Off to stop new requests; `"$helper" deepl-key delete` removes the saved key. A missing key, exhausted quota or network failure leaves the **original timed lyrics** available with a short status, but not an unlabelled provider translation that might be in the wrong language. Off restores the legacy provider translation. Local sidecars and embedded text are never sent. Successful generated lines are labelled **DeepL · machine translation**; selected provider tracks are labelled **provider translation** in both Panel and Stage.

The cache also remembers verified **Already in target language** results. Replaying that unchanged document in the same target, including Offline, does not request DeepL again while the entry remains cached. The first language check may still be billed; clearing or evicting the entry permits a new request.

**Privacy and rights:** when no complete matching provider translation or generated cache entry exists, enabling DeepL permits sending full provider lyric lines to DeepL, which may use subprocessors. The [DeepL API Developer terms §3.3.2](https://www.deepl.com/en/pro-license) allow indefinite storage of input/output on the free plan; paid-plan handling differs. Your key's usage, quota and charges are yours. A long song may use multiple DeepL requests; if a later batch fails, no partial translation is shown or cached, although earlier batches may have been billed. A provider's public API is not a blanket lyric-reuse licence: you are responsible for applicable source terms and rights. This plugin makes no claim of legal clearance and never publishes generated translations.

## Privacy and storage

- Lyric provider lookups and opted-in DeepL translation happen only in **Auto** mode. LRCLIB, AMLL, BiniLyrics and Unison requests identify the plugin in their `User-Agent`. Manual Search covers NetEase, LRCLIB and Kugou only.
- Local sidecars and embedded lyrics are read from the active local track; their text is not sent to a lyric provider or DeepL. Auto mode may still query providers using the track metadata when local lyrics are Unsynced.
- The plugin writes under `$XDG_CACHE_HOME/n501.karaoke/`, `$XDG_STATE_HOME/n501.karaoke/` and `$XDG_CONFIG_HOME/n501.karaoke/` (falling back to `~/.cache`, `~/.local/state` and `~/.config`). Directories are created `0700` and files `0600`. The four SQLite stores have fixed row limits:

  | File | Holds | Limit |
  | --- | --- | --- |
  | `$XDG_CACHE_HOME/n501.karaoke/lyrics.sqlite3` | Lyrics found automatically and lyrics you picked by hand | 65,535 entries (about 5 KB each typical); the least recently used go first if the cap is ever reached |
  | `$XDG_CACHE_HOME/n501.karaoke/translations.sqlite3` | DeepL translated lines or verified already-in-target results, keyed by original text, provider and target language | 100 entries; old entries go first |
  | `$XDG_STATE_HOME/n501.karaoke/track_offsets.sqlite3` | Timing offsets | 5,000 entries; the least recently changed go first |
  | `$XDG_STATE_HOME/n501.karaoke/search_aliases.sqlite3` | Search corrections: original track metadata, the query, and the matched result identity; no lyric text | 1,000 entries; the least recently saved go first |
  | `$XDG_STATE_HOME/n501.karaoke/stage.json` | Whether the user left Stage open; restored after a shell restart | One boolean |
  | `$XDG_CONFIG_HOME/n501.karaoke/deepl-api-key` | Your DeepL API key, only when you explicitly save one | One private key; never in the lyrics cache |

- **⋯ → Clear cache** removes automatically found lyrics and generated DeepL translations (including translations of manually selected lyrics); the next eligible play may fetch/translate them again. Manually picked lyrics, search corrections, timing offsets, Stage open state and your API key stay. Delete the key with `"$helper" deepl-key delete`; remove the listed files if you want to clear all stored data.
- Diagnostics use bounded machine-readable errors and do not include lyric bodies, provider payloads, cookies, or headers.

## Troubleshooting

### No lyrics appear

Check that the player exposes stable title and artist metadata. In **Auto** mode, retry after confirming the provider toggles are enabled. In **Offline** mode, only local lyrics and existing cache entries can resolve.

### The result is line-timed instead of karaoke-style

That is expected when the selected document contains line timestamps without complete word spans. Try another provider or attach a word-timed local document; the UI keeps the limitation visible instead of fabricating progress.

### Coming from Kotonoha or N501 Verse 0.3

Kotonoha is no longer needed: on first use, 0.4 and later copy your hand-picked lyrics and timing offsets from its files once (read-only) and resolve everything else again.

### Lyrics in audio tags are ignored

Install `python-mutagen` (on Omarchy/Arch: `sudo pacman -S python-mutagen`). The panel's **⋯ → Details** view reports `embedded tags: unavailable` while it is missing. No shell restart is needed.

## Verification

From `plugins/n501.karaoke/` in the development repository:

```bash
python -m unittest discover -s tests -q
node tests/karaoke_model.test.cjs
python tests/qml_smoke.py
```

The Python and Node suites exercise the core/helper and projection model.
The QML smoke uses isolated fixtures, not your DeepL account, and opens brief
real windows on the current Wayland desktop. Avoid clicking those windows
during the run. It covers Panel/Stage, source-first translation, settings,
explicit consent, persistence and lifecycle errors.

For a focused UI check, use `KARAOKE_TRANSLATION_SETTINGS_ONLY=1` or
`KARAOKE_TRANSLATION_ONLY=1` before `python tests/qml_smoke.py`.
Tests and synthetic API checks do not establish translation quality across
the catalogue or constitute a public release.

## Repository layout

```text
manifest.json          Plugin metadata and shell entry points
Panel.qml              Native bar widget and panel composition
Service.qml            Playback lifecycle, lookup, correction, and offset owner
KaraokeLine.qml        Current-line renderer
KaraokeModel.js        Pure lyric projection logic
HanziScript.js         Generated Simplified/Traditional display table
bin/karaoke-lyrics     Resolver helper (one JSON document per call)
lyrics_core/           Lyrics Core: providers, parsers, matching, cache, offsets
tools/                 Development scripts (regenerates HanziScript.js)
tests/                 Local regression checks
```

## Credits

The Lyrics Core is derived from [Kotonoha](https://github.com/locez/kotonoha) by Locez (MIT), at commit `175cfcc`; its license and provenance are in [`lyrics_core/`](lyrics_core/UPSTREAM.md).

Demo media: "Heart On Redial" by Loveshadow, featuring Mana Junkie and Airtone — https://ccmixter.org/files/Loveshadow/26157 — CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/). The theme GIF, the preview, the bar clips, the panel and the Stage screenshot show its lyrics (0:49–3:41) as rendered by the real widget from a local word-timed `.lrc`. The lookup clip shows only a track title and the lookup steps, no lyrics. Backgrounds are the stock wallpapers of the Omarchy tokyo-night, gruvbox, catppuccin, nord, matte-black and catppuccin-latte themes.

CC BY 3.0 music and lyrics apply only to the demo media, not to the plugin (MIT).

## License

MIT. See [LICENSE](LICENSE). The Lyrics Core keeps Kotonoha's MIT notice in [`lyrics_core/LICENSE`](lyrics_core/LICENSE).

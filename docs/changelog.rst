Changelog
---------

2.3.18
^^^^^^
  - Fix ``SAMIWriter`` and ``DFXPWriter`` adding an extra space around
    inline-styled text (issue #467, PR #470). Both writers added a
    separator space after a closing tag, and ``SAMIWriter`` after every
    text node, even when the text next to it already had its own space, so
    ``Hello <b>world</b> end`` was written as ``Hello  <b>world</b>  end``.
    The space grew by one more on every round trip through WebVTT, SAMI or
    DFXP. The separator is now written only when neither side already has
    whitespace there, so text without its own spaces is separated as before.
  - Exclude lxml 6.2.0. With it, DFXP attributes read through
    BeautifulSoup lost their namespace prefix (``tts:fontStyle`` was read
    as ``fontStyle``), so styling and regions in DFXP input were lost or
    raised ``KeyError``. lxml 6.2.1 and earlier versions are not affected.

2.3.17
^^^^^^
  - Fix caption timestamps of 24 hours or more wrapping around to the
    time of day when written through the SRT, DFXP and WebVTT writers.
    ``Caption._format_timestamp`` used only ``timedelta.seconds`` and
    dropped ``timedelta.days``, so a recording longer than a day lost
    whole days on read-write round-trips (issue #458, PR #460).
    ``WebVTTWriter`` had its own copy of the helper and now reuses it.
  - Fix ``SRTWriter`` cutting timestamps to 12 characters, which dropped
    the last millisecond digit from 100 hours on (``100:00:03,500`` was
    written as ``100:00:03,50`` and read back as 3.050s).
  - Fix ``SRTWriter`` writing an empty line inside a cue when a line held
    only markup or a spacer (``<i></i>``, ``&nbsp;``). An empty line ends
    an SRT cue, so the rest of the cue was lost on re-read, or the file
    was rejected by ``SRTReader``. Such lines are now dropped.
  - Fix ``SAMIWriter`` silently dropping cues that end at or before their
    start once truncated to milliseconds (zero-length, inverted, or
    starting and ending within the same millisecond), a regression in
    2.3.14. Their text was lost from SAMI output only. A language made
    only of such cues was left out of the body, so it vanished on re-read;
    if it was the only language, the body was empty and ``SAMIReader``
    rejected the file with ``CaptionReadNoCaptions``. Such cues are now
    kept for 1 ms, so their text survives and the file always re-reads.
  - Fix ``SCCReader`` crashing with a bare ``ValueError`` on a timecode
    with a one-digit frame count (``00:00:01;5``), which it otherwise
    accepts, and on a malformed or missing one (issue #463, PR #464).
    One-digit frame counts now read like two-digit ones, and malformed
    timecodes raise ``CaptionReadTimingError``. A frame count of three
    digits or more (``00:00:01;125``), which could be read as that many
    frames, is now rejected the same way.
  - Fix ``SAMIReader`` crashing with raw Python exceptions on malformed
    input (issue #465, PR #466). A character reference above U+10FFFF or
    to a lone surrogate (``&#xD800;``) and an infinite start time
    (``Start=inf``) now raise ``CaptionReadSyntaxError`` and
    ``CaptionReadTimingError``. ``@media``, ``@import`` and comment rules
    in the stylesheet, and a language with CSS selector characters
    (``lang="e/"``), no longer crash the reader: the rules are ignored and
    the language is read. A hexadecimal reference with an upper-case
    ``X`` (``&#XE9;``), which also crashed, is now decoded.
  - Fix ``SCCReader`` erasing the last character of the row above when a
    row opens with a space, a background attribute code and a Backspace
    (``2080 97ad 94a1``), a common way to set a transparent background at
    column 0: ``today is`` was read as ``today i``. A Backspace sent once
    everything on its row had been erased, such as a second one after a
    space, reached into the row above or into another caption region the
    same way. Such a Backspace now erases no text. In a sample of 1000
    production SCC files, 21 lost text this way, in 1046 caption lines.
  - Fix ``SCCReader`` gluing words together around a background attribute
    code sent mid-row (``a `` + Background Green + ``bg green`` was read as
    ``abg green``). The code shows a space in place of the one sent before
    it, so the space is now kept. At the start of a row the background
    cell is still not written as text, and two background codes there in
    a row no longer crash the reader with ``IndexError``.

2.3.16
^^^^^^
  - Fix ``WebVTTWriter`` cues that are centered or right-aligned rendering
    off-center in players that do not support position alignment, such as
    Video.js (vtt.js) and VLC. The position is now written at the point
    ``align`` anchors the box at: ``align:center position:50% size:80%``
    instead of ``position:10%,line-left``, and ``align:right position:90%``.
    ``align:end`` is written at its right edge with ``,line-right``, and
    ``align:left`` and ``align:start`` are unchanged. A box with no size
    keeps reaching the screen edge, with its width now stated, and a box
    past the screen edge is cut at it, so the position stays within 100%.
  - Refactor the WebVTT position alignment math into ``geometry``:
    ``webvtt_anchor_position``, the inverse of ``webvtt_cue_span``, places
    a box for ``WebVTTWriter``, and both share one table with
    ``WebVTTReader``'s region layout. Output is unchanged.
  - Bump nltk (``transcript`` extra) from 3.10.3 to 3.10.4.

2.3.15
^^^^^^
  - Fix ``DFXPReader`` keeping only the last division of a language and
    reading nested divisions twice. Merged captions are sorted by start time,
    and a division without ``xml:lang`` inherits it from its nearest ancestor.
  - Fix ``SRTReader`` silently dropping every caption after a line that is
    not a caption number; it now raises ``CaptionReadSyntaxError``.
  - Fix ``SCCReader(simulate_roll_up=True)``, which never built the roll-up
    window. Each caption now holds the 2-4 rows on screen, one per line, and
    the option can be passed to the constructor (and ``CaptionConverter``).
  - Fix ``SCCReader.read(offset=...)`` keeping captions that end before the
    offset; they are dropped, as with ``WebVTTReader``'s time shift.
  - Fix ``SCCWriter`` erasing the character before each extended character
    ("ação" read back as "aão"); a standard substitute is now sent first.
  - Fix ``WebVTTWriter`` positioning non-left-aligned cues from the wrong
    edge (now ``position:N%,line-left``), always write ``align``, and write
    vertical cues along their own axes.
  - Fix ``WebVTTReader`` cue placement to match WebVTT: unqualified and
    computed positions, ``size``-only cues, vertical cues and regions. Invalid
    cue settings are now ignored instead of kept.
  - Fix ``DFXPWriter``, ``SAMIWriter`` and ``SCCWriter`` placing WebVTT cues
    by their anchor instead of their left edge, and not shrinking a cue too
    wide for the screen.
  - Fix ``Layout.fit_to_screen`` squeezing a box near the bottom to 1.67% of
    the screen height; boxes are now at least one 6% row deep.

2.3.14
^^^^^^
  - Fix ``WebVTTReader(time_shift_milliseconds=...)`` producing negative cue
    times, which WebVTT, SRT and DFXP output wrapped to the end of a 24-hour
    clock (``23:59:59.500``) and SAMI wrote as a negative ``start``. After a
    negative shift, a cue crossing 0 now starts at ``00:00:00.000`` and keeps
    its end, and a cue ending at or before 0 is dropped; if every cue is
    dropped, ``CaptionReadNoCaptions`` is raised. With
    ``ignore_timing_errors=False``, clamped cues no longer fail the
    start-ordering check. Zero and positive shifts are unchanged.
  - Fix ``WebVTTReader`` not closing a cue with no text at the blank line
    that ends it, so the next block was read as that cue's text: a following
    cue's ID appeared above its caption, and a ``NOTE`` comment, ``STYLE``
    block or ``REGION`` block became a caption at the empty cue's time; these
    blocks are now skipped. Empty cues are still dropped; the
    following ID now counts towards the duplicate-ID warning. Text after an
    empty cue that is not part of a cue is now ignored, so a file whose only
    text sits there raises ``CaptionReadNoCaptions``. Files without empty
    cues are unchanged.
  - Fix ``SAMIWriter`` writing out-of-order ``<SYNC>`` start times when cues
    overlap, and clearing the next cue early in languages other than the
    first. Overlapping cues are now merged: each ``<SYNC>`` repeats every
    cue still on screen, start times never decrease, and no start time
    appears twice. Zero-length cues are no longer written. Cues that touch
    or have a gap between them are written as before.

2.3.13
^^^^^^
  - Fix ``DFXPWriter``, ``LegacyDFXPWriter`` and ``SAMIWriter`` dropping the
    non-breaking spaces that indent a cue's first line, which drew centred
    and right-justified captions flush left. They are now written as
    ``&#160;``; indentation on later lines is unchanged.
  - Fix ``DFXPReader`` and ``SAMIReader`` stripping non-breaking spaces at
    the start of a line along with the markup's pretty-print whitespace, so
    line indentation now survives a round trip.
  - ``SCCReader`` line-length errors now end with ``(continues on the row
    without a row change)`` when a line ran long because the next line's
    text stayed on the same row with no PAC or row change of its own.

2.3.12
^^^^^^
  - Fix ``SCCReader`` misclassifying mid-line PACs by measuring them from
    the line's origin instead of the cursor. A same-row PAC near the cursor
    now continues the line rather than splitting it into two regions or
    cues, and Tab Offsets are recognised by command rather than coordinates.
    Skipped columns are kept as spaces, a PAC pointing back over the line
    overwrites it (a full row is 32 characters, not 34), and mid-row codes
    now count the column they occupy.
  - Fix ``SCCReader`` padding a wrapped line with blanks when its PAC
    carried a Tab Offset.
  - Fix ``SCCReader`` merging two positions into one ``Caption`` when a
    repositioning followed a line break with no text in between.
  - Fix ``SCCReader`` dropping the Tab Offset behind a doubled PAC.
  - Fix ``SCCReader`` letting an extended character's backspace erase a
    character on the row above or in another cue.
  - Fix ``SCCReader`` stamping the node that closes an italic run with the
    next position instead of its own.
  - Fix ``SCCReader`` placing a pop-on caption at its first line's column
    when a later line starts further left, which made the cue too narrow and
    wrapped that line. The cue now starts at its leftmost line, and lines
    starting further right are indented with non-breaking spaces (SMPTE RP
    2052-10), so centred and right-justified captions keep their shape.
  - Fix ``SRTWriter`` doubling spaces between text nodes and leaving a
    trailing space on every line but the last. Leading non-breaking spaces
    on a cue's first line are now kept.
  - Fix ``SCCWriter`` writing a non-breaking space as a pound sign; it is now
    a transparent space.
  - ``SCCWriter`` folds the non-breaking spaces indenting a line into its PAC
    column and Tab Offset instead of writing them as transparent spaces.
  - ``SCCWriter`` no longer always drops the previous cue's clear when there
    is no room to send it before the next cue loads; it holds the load back
    instead when that makes the smaller timing error.
  - ``TranscriptWriter`` no longer writes line indentation into the prose.

2.3.11
^^^^^^
  - Replaced the existing linting tools with Ruff
  - Added a linting check to the PyPI publishing workflow

2.3.10
^^^^^^^
  - Fix ``WebVTTWriter`` producing unparseable output for a ``Caption``
    whose text nodes carry more than one position — the path that emits one
    cue per position. Cues were written back to back with no blank line
    between them, fusing differently-placed text into one block with two
    timing lines (a ``BREAK`` on the boundary masked this, its newline
    standing in for the separator), and a missing ``layout_info`` on the
    first text node defeated the split entirely, collapsing the text into
    one cue that quietly adopted the second position. Grouping now keys on
    the layout a node is placed at, with the caption's own layout (or the
    ``CaptionSet``'s) standing in for a missing one.

  - Fix inline markup attributed to the wrong side of a position boundary,
    which left cues carrying unclosed or mismatched tags. Grouping is now
    decided before rendering, so an opening ``STYLE`` tag joins the text
    that *follows* it, and a closing tag joins the group of the most recent
    unclosed opening tag for the same span, paired on the tag's content
    keys rather than on stack position. Previously an ``<i>`` belonging to
    the second position landed at the end of the first; overlapping spans
    (``<i>a<u>b</i></u>``) had each cue close the other's tag; and a
    karaoke timestamp tag, which opens nothing, threw off every later
    closing tag in the caption. Tag balance is now independent of where the
    input placed its tags, at the cost that a span crossing a boundary keeps
    its style only on its opening tag's group. Trailing ``BREAK`` nodes are
    also dropped from each group, and the blank-line ``&nbsp;`` guard now
    looks back past ``STYLE`` nodes and stops at the previous ``BREAK``, so a
    cue no longer ends with a bare closing tag or gains a spurious blank
    line.

  - Fix ``WebVTTWriter`` emitting a cue of a single space at near-zero
    width, which many players draw as a background-filled bar. A trailing
    space left by a style code can land past a position boundary; such a
    group is now dropped unless it is the only one, so a deliberately empty
    caption keeps its place in the timeline.

  - ``WebVTTWriter`` now strips whitespace from the start and end of every
    cue text line, and emits no cue for a caption that renders to nothing.
    WebVTT collapses padding at a line's edges and ``WebVTTReader`` drops
    it, so nothing changes on screen; padding next to inline markup rather
    than at a line edge is left alone, as before. Output does change for
    single-position captions — ``SCC→VTT``, ``DFXP→VTT`` and ``SAMI→VTT``
    are all affected, the last no longer emitting cue lines of nothing but
    spaces — and write → read → write becomes a fixed point.

  - Fix ``DFXPWriter`` discarding a position carried by a text node. Only a
    position sitting on a ``STYLE`` node was written, so bare text rendered
    wherever its ``<p>`` pointed — silent displacement for the per-node
    positioning ``SCC`` produces, and, with no style span involved at all,
    both positions lost and their text concatenated without a separator.
    Nodes are now split into runs sharing one region, and a run whose region
    differs from the one already in effect is wrapped in a ``<span>``
    carrying it, so every distinct positioned layout holding visible text
    reaches ``<head><layout>`` and renders at its own position. Grouping keeps a
    ``<br/>`` between two nodes of one region inside that region's span
    rather than splitting the run in two. A style tag whose partner falls
    outside its run — one crossing a region boundary, or left unclosed —
    still takes no wrapper of its own, since that span would cross another
    and break well-formedness, but it no longer costs the text beside it a
    wrapper too. Captions whose nodes carry no layout of their own, or one
    matching the enclosing ``<p>``'s, are unchanged.

  - Fix ``DFXPWriter`` closing spans it never opened, emitting a stray
    ``</span>`` — invalid XML — for any unclosed ``STYLE`` node whose content
    maps to no attributes, such as a WebVTT karaoke timestamp tag.

2.3.9
^^^^^^
  - Fix ``SCCReader`` inserting phantom ``BREAK`` nodes when two independent,
    simultaneously-timed captions are placed at different screen positions
    and the PAC sequence between them involves a row jump. ``_PositioningTracker``
    now only treats a row jump as a simple line break (same cue) when it
    moves to the very next row (``row + 1``); a skipped row, a jump
    backwards, or (in paint-on mode only) a row+1 jump paired with a column
    jump larger than a tab offset is treated as a repositioning (new cue)
    instead, since those patterns indicate an unrelated region rather than
    text wrapping onto the next line. Previously, any row jump of 1-3 rows
    was treated as a break, which could inflate single-line cues into
    multi-line ones with ``&nbsp;``-only lines or merge two
    independently-positioned simultaneous captions into a single,
    wrongly-positioned cue — producing overlapping/repositioned captions
    and visible black bars in ``WebVTTWriter`` output.

    ``InstructionNodeCreator`` also no longer inserts its decorative
    mid-row spacing character while a repositioning is pending, since doing
    so was silently clearing the pending flag before the real position
    update arrived.

  - Fix ``SAMIReader`` raising a bare ``ValueError`` when a ``<sync>`` tag's
    ``start`` attribute is present but not numeric. It now raises
    ``CaptionReadTimingError`` like the missing-start case.

  - Fix ``SAMIReader`` raising ``AttributeError`` when a tag has a valueless
    ``class`` (or ``lang``) attribute. Such attributes carry no language
    information and are now ignored.

  - Fix ``SRTReader`` raising a bare ``IndexError`` or ``ValueError`` on
    malformed input (a caption number with no timing line after it, a timing
    line missing ``-->``, or a timestamp with missing or non-numeric fields).
    The reader now raises ``CaptionReadSyntaxError`` like its other read
    errors.

2.3.8
^^^^^^
  - Fix ``WebVTTReader`` silently discarding the ``position:`` cue setting
    when ``line:`` is not present. The reader now creates a valid ``Layout``
    origin using the parsed horizontal position and a default vertical
    position based on cue line count (last grid row for single-line cues,
    adjusted upward by one row per extra line for multi-line cues so
    content stays within the viewport). This restores correct VTT→DFXP
    and VTT→SAMI conversions for position-only cues.

  - Fix ``WebVTTReader`` silently discarding the ``line:`` alignment qualifier
    (e.g. ``line:80%,center``). A new ``LineAlignmentEnum`` and
    ``Layout.line_alignment`` field now store the qualifier, and the
    ``DFXPWriter`` maps it to ``tts:displayAlign`` (start→before,
    center→center, end→after). The ``WebVTTWriter`` non-passthrough path
    also emits the qualifier when present.

  - Add ``font-family``, ``font-size``, ``text-shadow``, ``opacity``, and
    ``line-height`` CSS property parsing to ``WebVTTReader``. These values
    are now preserved through VTT→VTT and VTT→SAMI conversions, and mapped
    to ``tts:fontFamily``, ``tts:fontSize``, ``tts:textOutline``,
    ``tts:opacity``, and ``tts:lineHeight`` in DFXP output. Base ``::cue``
    styles using these properties now correctly cascade to bare text (not
    only class-scoped spans) in DFXP and SAMI output.

  - Fix ``SAMIReader`` not recognizing ``text-align`` when it is not the
    first property in an inline ``Style=""`` attribute. The leading
    whitespace from semicolon splitting was not stripped, causing the
    property name comparison to fail silently.

  - Add compound class selector parsing (``::cue(.bold.yellow)``) to
    ``WebVTTReader``'s STYLE block handling. Selectors with multiple
    dot-separated classes now match spans carrying all listed classes
    (including superset spans with additional classes). Compound selectors
    cascade with higher specificity than single-class selectors, and
    round-trip correctly through ``WebVTTWriter`` and ``DFXPWriter``.

  - Fix quoted ``font-family`` names (e.g. ``"Helvetica Neue"``) producing
    malformed XML in DFXP output. The reader now strips CSS quotes at parse
    time, and ``WebVTTWriter`` re-quotes multi-word font names on output.

2.3.7
^^^^^^
  - Fix ``SCCWriter`` merging multi-line captions into a single line when
    the source positions them at the bottom of the screen (Y >= 86%,
    base_row 15). The writer now stacks lines upward from row 15 so each
    line gets a distinct PAC code and survives a roundtrip without merging.

  - Fix ``SCCWriter`` producing negative-duration cues when dense input
    (cue spacing < code transmission time) causes start-time drift beyond
    the original end time. The writer now suppresses the clear command
    rather than emitting an invalid timestamp.

  - Fix ``SAMIWriter`` emitting ``class=""`` when the classes list is empty
    (e.g. from YouTube auto-generated VTT files with bare ``<c>`` karaoke
    tags). The writer now skips the class attribute entirely for empty lists.

  - Fix ``SAMIReader._translate_attrs`` raising ``IndexError`` when a tag's
    ``class`` attribute parses to an empty list. The reader now treats an
    empty class list the same as a missing class attribute.

2.3.6
^^^^^^
  - Fix ``fit_to_screen()`` producing negative or zero extent when origin
    is at or beyond 90% horizontal / 95% vertical. An early-return guard
    now preserves the layout unchanged for these edge-of-screen origins
    instead of computing ``90 - origin`` (which yielded 0 or negative).

  - Fix ``Size.from_string()`` rejecting negative values (e.g. ``"-5%"``).
    The regex now accepts an optional leading minus sign.

  - Add ``VW`` and ``VH`` viewport units to ``UnitEnum``. DFXP/TTML files
    using ``tts:origin="10vw 10vh"`` or ``tts:extent="80vw 50vh"`` now
    parse without error. ``as_percentage_of()`` treats them as equivalent
    to percentages; the default ``relativize=True`` writer path converts
    them to ``%`` so they never leak into output.

  - DFXP writer: relativize and fit-to-screen the language-level
    ``layout_info`` (the ``<div region="...">`` layout), not just
    per-caption layouts. Previously the language-level layout was written
    raw, causing duplicate regions in output.

  - WebVTT reader: tolerate header metadata lines (e.g.
    ``Kind: captions``, ``Language: en``) between the ``WEBVTT`` signature
    and the first blank line, per W3C spec. Files missing a blank line
    anywhere after the header still raise ``CaptionReadSyntaxError``.

  - WebVTT reader: parse position and line alignment sub-values
    (``position:50%,line-left``, ``line:80%,center``). The alignment
    qualifier is now stored in ``Layout.position_alignment`` instead of
    being silently discarded.

  - Fix incorrect origin when converting VTT cues with position
    alignment ``center`` or ``line-right``/``end`` to DFXP or SCC.
    Previously the position percentage was stored directly as origin.x,
    which is only correct for ``line-left``/``start``. For example,
    ``position:50%,center`` with ``size:60%`` now correctly produces
    ``origin.x = 20%`` (50% − 60%/2) instead of the wrong ``50%``.
    ``fit_to_screen()`` resolves the alignment before computing the
    output region; the result is clamped to 0% so negative origins
    cannot occur.

  - SCC reader: reject timecodes with frame numbers >= 30. Previously
    the parser silently divided the out-of-range value by 30, producing
    garbage microsecond offsets (e.g. frame 45 added 1.5 extra seconds).
    A new ``_validate_frame_numbers()`` check now raises
    ``CaptionReadTimingError`` listing all invalid timecodes. The old
    warning-only behaviour in ``start_at`` has been removed.

2.3.5
^^^^^^
  - Fix SCC positioning lost on conversion to VTT/DFXP/SAMI. The
    ``is_positional_anchor`` flag introduced in 2.3.2 blanket-suppressed all
    SCC row/column positioning in all three writers. Captions with intentional
    non-default positions (top-of-screen music notes, left-aligned text at
    specific columns) were collapsing to center-bottom.

  - Remove ``is_positional_anchor`` from ``Layout`` entirely. SCC row/col
    coordinates are valid positional data and should pass through to output
    formats as ``align:left position:N% line:N% size:N%`` (VTT),
    ``tts:origin`` regions (DFXP), and ``margin-left/margin-top/width`` CSS
    (SAMI).

  - RP 2052-10 center-alignment promotion remains functional for cues
    without explicit positioning (VTT/SRT/SCC sources → DFXP/SAMI output).

2.3.4
^^^^^^
  - Auto-detect and repair double-encoded UTF-8 in all readers. When input
    text has been misread as CP-1252 and re-encoded (e.g. ♪ stored as â™ª),
    ``BaseReader._decode_content()`` now reverses the corruption and logs a
    warning. Clean UTF-8 input is never modified.

2.3.3
^^^^^^
  - All readers (SCC, DFXP, WebVTT, SAMI, SRT, MicroDVD) now accept
    ``bytes`` input in addition to ``str``. UTF-8 decoding and BOM
    stripping are handled by a shared ``BaseReader._decode_content()``
    method. Invalid UTF-8, empty bytes, and non-string/non-bytes inputs
    raise ``InvalidInputError`` with descriptive messages.

  - WebVTT reader: removed its reader-specific bytes handling in favor
    of the shared implementation.

2.3.2
^^^^^^
  - RP 2052-10 compliance for all 25 conversion paths: when source format's
    visual default is CENTER (VTT/SRT/SCC) and target default is LEFT/START
    (DFXP/SAMI), explicitly emit center alignment. DFXP/SAMI sources retain
    their original alignment for round-trip fidelity.

  - DFXP writer: suppress ``tts:origin`` from SCC positional layouts
    (row/column anchors), emit ``tts:textAlign="center"`` instead.

  - WebVTT writer: suppress SCC positional cue settings (``align:left
    position:N% line:N% size:N%``). SCC coordinate anchors are not visual
    alignment — omitting lets VTT default to center.

  - SAMI reader: apply ``text-align: left`` only at the root layout level;
    child layouts now inherit from parent rather than being forced to left.

  - SAMI writer: emit semantic tags (``<i>``, ``<b>``, ``<u>``) instead of
    ``<span style="...">``. Add trailing ``&nbsp;`` sync to clear the final
    caption at its end time.

  - Geometry: add ``is_positional_anchor`` flag to ``Layout`` to distinguish
    SCC coordinate-system positioning from visual text alignment.

  - Alignment preservation now uses an explicit ``visual_alignment_default``
    attribute on ``CaptionSet`` (set by each reader) rather than inferring
    intent from missing layout objects. Writers compare source vs target
    defaults via ``BaseWriter._get_visual_alignment_default()``.

  - Codebase-wide readability pass: dict lookups replace if/elif chains,
    ``@total_ordering`` on ``Size``, ``__eq__`` returns ``NotImplemented``,
    writer signatures unified to ``**kwargs``, dead code removed
    (``NodeCreatorFactory``, ``Caption.is_empty``, ``Layout.__ne__``).
    Net −105 lines across 17 files, no behavioral changes.

2.3.1
^^^^^^
  - SAMI writer: fix text-align:left regression for SCC-sourced captions.
    The 2.3.0 SAMI writer emitted text-align from Layout alignment, but
    SCC's alignment is a positional anchor (origin-based), not a text
    alignment intent. Skip text-align when the caption has an explicit
    origin.
  - SAMI writer: emit integer milliseconds in <sync start> attributes.
    SCC timing produces floats, causing ``start="1800.0"`` which violates
    the SAMI spec (integer milliseconds required) and breaks some players.

2.3.0
^^^^^^
  Production-ready WebVTT input: all writers now consume the WebVTT
  reader's structured output (styles, regions, Layout positioning),
  completing the work to enable WebVTT as a caption input format in
  Media Manager.

  - Accommodate all writers (SCC, DFXP, SAMI, SRT) to the WebVTT
    reader's new structured output (styles dict, regions dict, Layout
    with positioning/alignment/writing_direction) enabling WebVTT as
    input format in Media Manager.
  - DFXP reader: regex-based detect() requiring both <tt> and </tt>
    to eliminate false positives; implement TTML tick metric (Nt) with
    ttp:tickRate support; read ttp:frameRate and ttp:frameRateMultiplier
    from <tt> instead of hardcoding 30fps.
  - WebVTT writer: re-emit STYLE blocks on roundtrip, emit
    vertical:rl|lr from Layout, fix _format_css_declarations to
    reverse-map internal keys to valid CSS.
  - WebVTT reader: propagate ::cue base styles (italic/bold/underline)
    onto bare text as STYLE nodes; warn when multiline cue line:%
    extends beyond viewport.
  - Preserve REGION blocks through VTT→VTT roundtrip; add ``regions``
    param to CaptionSet with get_regions()/set_regions().
  - SCC writer: map positioning and styles to CEA-608 codes (line:% →
    PAC rows, align → column indents + tab offsets, italics/underline →
    mid-row codes, unsupported styles silently dropped).
  - DFXP writer: emit ``tts:writingMode`` on regions (vertical:rl →
    tbrl, vertical:lr → tblr, horizontal omitted); include
    writing_direction in "has positioning data" check so vertical-only
    captions get a dedicated region.
  - DFXP writer: emit ``tts:backgroundColor`` on spans/styles from
    WebVTT/SAMI sources.
  - Split pycaption/dfxp/ into constants.py, reader.py, writer.py
    (same pattern as scc/ and webvtt/). Public API unchanged —
    ``__init__.py`` re-exports all symbols.
  - SAMI writer: align with WebVTT reader's structured output — emit
    ``classes`` as ``class=`` attribute (not inline CSS), emit text-align
    from Layout, produce valid CSS in stylesheet for VTT class styles,
    filter non-CSS keys (webvtt_positioning, writing_direction), silently
    drop writing direction (SAMI has no writing-mode).
  - Split pycaption/sami.py into pycaption/sami/ package. Public API
    unchanged. Reader: inline dead hooks, extract helpers, add docstrings.
    Writer: fix rules-dict mutation, remove dead ``_encode``, staticmethods.
  - WebVTT writer: always emit ``HH:MM:SS.mmm`` timestamps (never
    ``MM:SS.mmm``); encode ``&nbsp;``, ``&lrm;``, ``&rlm;`` named entities
    on output; fix ``position:0%`` silently dropped (use ``is not None``
    instead of truthiness for position/line/size).
  - WebVTT reader: accept ``bytes`` input (auto-decode UTF-8); track cue
    identifiers and warn on duplicates; skip REGION blocks during parse
    (no longer treated as cue text); expand ``_VISUAL_KEYS`` to include
    color, background-color, font-family, font-size for base-style
    wrapping; ``_covers_base()`` uses key-presence semantics.
  - DFXP/SAMI writers: replace ``open_span`` boolean with ``_span_stack``
    list for proper nested span support — previously a nested style node
    would prematurely close the outer span.
  - Remove dead ``Region`` class from geometry.py; remove
    ``CaptionLineLengthError`` from ``__init__.py`` public re-exports.

  **Breaking:**

  - ``from pycaption import CaptionLineLengthError`` no longer works.
    Import directly from ``pycaption.exceptions`` if needed. The class
    was unused within pycaption and is deprecated.

2.2.28
^^^^^^
  - Update WebVTT reader to parse the full VTT feature set, enabling
    it as a caption input format in Media Manager.
  - Parse WebVTT cue settings (position, line, size, align, vertical)
    into structured Layout objects. Integer line numbers (line:3) and
    percentage values (line:75%) are both converted to viewport
    percentages; vertical:rl|lr is stored as WritingDirectionEnum.
  - Parse STYLE blocks: extract ::cue CSS rules (font-style,
    font-weight, text-decoration, color, background-color) and resolve
    them onto <c.classname> spans at read time with correct cascade
    (::cue base < ::cue(.class) specificity).
  - Add WritingDirectionEnum to geometry.py and extend Layout with
    writing_direction field (included in __eq__, __hash__, __bool__,
    serialized()).
  - Filter ::cue-prefixed style keys from DFXP and SAMI writers to
    prevent invalid selectors in output.
  - Tag selectors (::cue(b)) are intentionally skipped — only bare
    ::cue and class selectors are supported.
  - Harden WebVTT header validation: detect() now checks the first
    line only (not substring match anywhere in file) and _validate_header()
    enforces a blank line after the WEBVTT signature.
  - Strip UTF-8 BOM (U+FEFF) in both detect() and read() so
    BOM-prefixed files no longer fail to parse.
  - Track NOTE blocks with in_note_block state in _parse(),
    _parse_regions(), and _parse_style_blocks() so that "-->" inside
    comments no longer crashes the parser or triggers false timing lines.
  - Reorder condition checks in _parse_style_blocks() so that "-->"
    inside STYLE block CSS content does not prematurely terminate
    style parsing.
  - Replace manual entity .replace() calls with html.unescape() to
    support numeric character references (&#169;, &#x266B;) and all
    HTML named entities. Note: &nbsp; now correctly decodes to U+00A0
    (non-breaking space) per spec, rather than U+0020.

2.2.27
^^^^^^
  - Implement WebVTT inline markup tag parsing in the reader. The
    tag-stripping regex is replaced with a proper parser that converts
    <i>, <b>, <u>, <c>, <lang>, <ruby>, <rt>, and timestamp tags into
    CaptionNode.STYLE open/close pairs, enabling correct round-trip
    through the WebVTT writer and cross-format conversion (e.g.,
    VTT italic → DFXP tts:fontStyle="italic").
  - WebVTT writer: add _convert_structural_tag() to emit class, lang,
    ruby, and timestamp tags from STYLE nodes. A has_text_style flag
    prevents double-emission when nodes already resolve to i/b/u tags.
  - Unrecognized angle-bracket content (e.g. <LAUGHING>) is now
    preserved as literal text instead of being silently dropped.
  - Auto-close unclosed inline tags at cue end per W3C spec,
    preventing unbalanced nodes that produce invalid output.

2.2.26
^^^^^^
  - Implement WebVTT REGION block parsing in the reader. Cues
    referencing a region now get proper origin/extent geometry
    computed via W3C TTML-WebVTT mapping formulas, enabling correct
    cross-format conversion (e.g., VTT with regions → DFXP produces
    correct tts:origin and tts:extent).
  - Fix .x/.y typo in geometry.py fit_to_screen() — the Y-axis
    safety guard was checking X twice instead of both axes.
  - Fix _remove_noop_off_on_italics typo in SCC specialized_collections.
  - Add empty-collection guard in _remove_spaces_at_end_of_the_line.
  - Replace magic numbers with named _InstructionNode constants.
  - Remove dead _remove_styles() method from WebVTT reader.
  - Remove redundant if-guard and unused class attributes in WebVTT writer.

2.2.25
^^^^^^
  - Add drop-frame timecode support to SCCWriter via a new
    ``drop_frame=False`` parameter. When enabled, timestamps use the
    standard 10-minute block method with semicolon separators.
  - Refactor SCCWriter timing pipeline: exact token counting,
    monotonic frame deduplication, and caption splitting at 80 tokens.
  - Extract ``SCC_TOKENS_PER_CAPTION_MAX`` as a named constant.
  - CI: guard coverage-parsing step on test success.

2.2.24
^^^^^^
  - Fix SCC ingestion error when a doubled italic-off mid-row code
    (9120 9120) appears before punctuation. The punctuation lookahead
    now skips the error-correction duplicate, preventing an unwanted
    space that pushed lines past the 32-character limit.


2.2.23
^^^^^^
  - bumps nltk from 3.9.1 to 3.9.4.
  - Fix SCC writer producing out-of-order timestamps when a short
    caption is immediately followed by a longer one.
    The buffer lead-time calculation could
    push a caption's start before its predecessor;
    now clamped to preserve chronological order.
  - Fix DFXPReader producing None entries in CaptionList when
    empty <p> elements yield zero parsed nodes, causing
    AttributeError in merge_concurrent_captions() and SRTWriter.

2.2.22
^^^^^^
  - Fix: EDM (Erase Displayed Memory) command now
    correctly clears displayed captions in paint-on
    and roll-up modes.

2.2.21
^^^^^^
  - supports multi-row jumps: small jumps (1-3 rows)
    emit the correct number of line breaks,
    large jumps (4+ rows) trigger repositioning instead
  - clear positioning state at caption boundaries
    (EOC, roll-up, paint-on, clear commands)
  - Code reformatted with Black/isort across the codebase
  - Added missing tests for _PositioningTracker,
    Alignment.from_horizontal_and_vertical_align
    - Bump actions/checkout from v2 to v4 in CI workflow
    - Replace unmaintained archive/github-actions-slack with
      slackapi/slack-github-action@v3.0.2 (fixes Node.js and
      set-output deprecation warnings)

2.2.20
^^^^^^
- update apache license and copyright year

2.2.19
^^^^^^
- Remove support for python 3.8 and 3.9.

2.2.18
^^^^^^
- Update changelog and new release tag.

2.2.17
^^^^^^
- Update nltk from 3.8.0 to 3.9.1.

2.2.16
^^^^^^
- Update copyright details.

2.2.15
^^^^^^
- Always skip doubled special characters, not just in case the cue starters are doubled.

2.2.14
^^^^^^
- Fix an issue with WebVTT writer text positioning on break inside a cue.
- Prevent creating a repositioning command to the same coordinates.

2.2.13
^^^^^^
- Mid-row codes only add spaces only if there isn't one before.
- Mid-row codes add spaces only if they affect the text in the same row (not adding if it follows break or PACS).
- Remove spaces to the end of the lines.
- Close italics on receiving another style setting command.
- Throw an CaptionReadNoCaptions error in case of an empty input file is provided.
- Ignore repositioning commands which are not followed by any text before breaks.
- Mid-row codes will not add the space if it is in front of punctuation.
- Fix a bug with background codes when the InstructionNodeCreator collection is empty.
- Fix a bug WebVTT writer adding double line breaks.

2.2.12
^^^^^^
- Pinned nltk to 3.8.0

2.2.11
^^^^^^
- A space should not be placed before a mid row code if it follows a PAC command or a Tab Offset
- The backspace command should be treated like other commands and duplicates should be skipped if PAC commands are duplicated
- Prevent webvtt writer from creating a new cue in case of line break
- In case of style setting PAC which also breaks the line, we add the break first, then the style tag

2.2.10
^^^^^
- Yanked.

2.2.9
^^^^^
- Yanked.

2.2.8
^^^^^
- Honor backspaces on captions in scc files
- When mid-row codes which are preceded by a PAC command don't add spaces
- Mid row codes which don't follow after a PAC and don't have a style reset command before will add a space to the end of the previous text node
- Mid row codes which don't follow after a PAC and have a style reset command before will add a space to the beginning of the next text node
- Background color codes to delete the space in front

2.2.7
^^^^^
- The cursor moves automatically one column to the right after each character or Mid-Row Code received.

2.2.6
^^^^^
- Pass the caption cue time with all error messages.

2.2.5
^^^^^
- Yanked.

2.2.4
^^^^^
- Skip duplicated extended characters.

2.2.3
^^^^^
- Add new substitute character to ignore before extended character in SCC input files

2.2.2
^^^^^
- Remove support for Python 3.6 & 3.7
- Restrict SCC source files to 31 characters per line (32 will throw an exception)
- Bump readthedocs-sphinx-search from 0.3.1 to 0.3.2
- Change Apache copyright licensing (ending) copyright year

2.2.1
^^^^^
- Ignore the substitute character that comes before the extended character in SCC files.

2.2.0
^^^^^
- Added support for Python 3.11
- Added support for Beautifulsoup 4.12.2
- Remove support for Beautifulsoup < 4.12.1
- DFXP captions now end consistently with a newline

2.1.1
^^^^^
- Added nltk as transcript dependency

2.1.0
^^^^^
- Remove upper limit for dependency versions to solve vulnerabilities

2.0.9
^^^^^
- Changed DFXPReader default horizontal alignment from 'center' to 'start'
- Updated WebVTT horizontal alignment from 'middle' to 'center'

2.0.8
^^^^^
- Added support for Python 3.10
- Added default start align to WebVTTWriter

2.0.7
^^^^^
- Implemented skipping duplicate special characters for SCCReader
- Added support for beautifulsoup 4.10 and lxml 4.8
- Added pytest and pytest-lazy-fixture as development dependencies

2.0.6
^^^^^
- Updated Size.from_string() to accept 0 size without measuring unit
- Replaced ValueError with CaptionReadSyntaxError for invalid sizes passed to Size.from_string()
- Updated DFXPReader timestamp validation according to TTML time expression specs
- Updated flashing cues validation for SCCReader to raise a CaptionReadTimingError
- Fixed SCC translator not recognising special and extended characters
- Raise CaptionReadTimingError for missing 'start' on SAMIReader

2.0.5
^^^^^
- Updated DFXPReader to ignore paragraphs that only contain spaces, tabs or new lines
- Added CaptionReadTimingError for invalid SCC timestamps
- Added CaptionReadSyntaxError for invalid colors in SAMIReader
- Raise CaptionReadTimingError when missing 'begin' or 'end' and 'dur' time on DFXPReader

2.0.4
^^^^^
- Updated the counting of frames to happen after processing SCC commands
- Made all SCC-sourced captions which have a difference of up to 5 frames between them more fluid

2.0.3
^^^^^
- Implemented time shift for WebVTTReader
- Removed WebVTTWriter 'start' position alignment
- Updated the SCC Pop-On caption timing logic
- Fixed the correction of end times for multiple last captions
- Fixed bug when flushing implicit buffers and old key was None

2.0.2
^^^^^
- Implemented Tab Offset commands for SCCReader
- Implemented caption safe area limits (80% horizontally and 90% vertically)
- Implemented SCC translator

2.0.1
^^^^^
- Added newline between merged SRT captions with overlapping timestamps
- Updated tests for SAMI format
- Updated tests for SRT format
- Added zero padding to 1-digit hours outputted by WebVTTWriter

2.0.0
^^^^^
- Dropped support for Python 3.5
- Updated tests to run using pytest
- Added pre-commit config

1.0.7
^^^^^
- Fixed issue with SCC paint-on buffer not being cleared after storing
- Removed null DFXPReader captions from the resulting caption list
- Updated SCCReader double command handling to include the positioning and tab offset case

1.0.6
^^^^^
- Added MicroDVD format
- Fix for missing end times when reading multiple SAMI paragraphs inside a SYNC
- Fix for wrong order when multiple SRT captions have the same timestamp
- Fix for DFXP timestamps adding leading zeros to 2-digit hours
- Added support for BeautifulSoup 4.9
- Added tests for SCC to DFXP conversion when the source contains ampersands
- Added support for Python 3.9

1.0.5
^^^^^
- Added language parameter to WebVTTWriter
- Fix for TranscriptWriter merging words at caption boundary
- Updated documentation with positioning information
- Updated DFXP reader to fallback to the document's language if no language is present on individual <div>
- Introduced PYCAPTION_DEFAULT_LANG environment variable and set it to default to 'und'
- Fixed DFXPReader timestamp validation to accept frames and frames conversion to microseconds

1.0.4
^^^^^
- Included tests in PyPI tarball
- Ignore WebVTT empty cues instead of raising an exception
- Updated BeautifulSoup version to >=4.8.1,<4.9 and fixed failing tests
- Handled index error when sending bad timestamp for DFXP format

1.0.3
^^^^^
- Fixed issue with SCC reader including both special characters and their potential substitute
- Modified enum34 dependency to versions under Python 3.4
- Removed Python 3.4 and added 3.6, 3.7 and 3.8 to Travis tests

1.0.2
^^^^^
- Fixed typos in SCC positioning codes
- Added missing SCC positioning codes to positioning map

1.0.0
^^^^^
- Added Python 3 support

0.5.x
^^^^^
- Added positioning support
- Created documentation

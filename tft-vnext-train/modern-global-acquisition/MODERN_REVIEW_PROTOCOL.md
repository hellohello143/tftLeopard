# Modern global TFT still-image diagnostic protocol
These counts are acquisition/scene review, not labels, benchmark scores, model
training data, or independent match counts. December publication is not capture
date or confirmed exact set patch. The global client began Set 19 on Dec 2;
individual clips require provenance to distinguish patch/date.

1. Verify source page metadata, access/scope. Use only still-image URLs,
   including ordinary static video preview stills where appropriate; no media
   stream, video/audio download or extraction.
2. Use bounded review_static.py importer after checking source permissions,
   record byte SHA-256 and dimensions privately. Zero training permission derives
   from public visibility alone.
3. Manually distinguish combat/planning, carousel, partial unit closeup,
   selection UI, non-game, or transition. Distinguish original preview resolution
   from active letterboxed image; do not upscale and call it native.
4. Group by match, creator, capture date and source video. Unknown match identity
   means source-group correlation remains. Source-group hash ascending selection
   is only a predeclared development diagnostic, not the locked 1,000.
5. Independently label readable boxes before inference. Hidden/unreadable values
   stay null. Do not infer identity from generic video title, appearance from
   older sets, or unverified roster context.
6. Publish only aggregate metrics and original code. Exclude raw preview pixels,
   private URLs/source IDs and per-row data unless authorized for release.
7. Use locked 1,000 distinct native game screenshots only after real held-out
   core HUD accuracy and CPU latency gate passes, with independent holdout
   ownership. These previews do not count toward that benchmark.

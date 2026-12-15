# PaletteAssist v0.1.0

PaletteAssist helps a design-system maintainer check readable foreground/background combinations before changing a theme. Give it the colors used for each declared state and the alternative colors the team actually allows. It reports which combinations fail, then finds the least-cost shared-token adjustment that preserves every declared contrast minimum. A shared token changes once for all states that use it. If no assignment works, it returns HOLD and does not emit a patch.

This covers the design-time opaque-sRGB contrast subset of StackWeft SW-28-03, Visual assistance. It does not infer requirements from page content, inspect a rendered application, label images, or certify accessibility. AnchorAccess covers links and navigation, not this color/state workflow.

## Try it

Extract the ZIP and use Python 3.10 or later. Runtime is offline and standard-library-only; these commands do not edit CSS.

    python -B paletteassist.py data/compiled.json
    python -B paletteassist.py data/proposed.json
    python -B paletteassist.py data/proposed.json --repair
    python -B derive.py bootstrap.css regenerated
    python -B -m unittest discover -v

The first command checks 24 unchanged Bootstrap v5.3.3 text and background pairs across eight button variants and three enabled states; all 24 pass their stated 4.5:1 contrast minimum. The second tests a deliberately separate proposal to force white labels across the same fixed backgrounds. It holds nine combinations. The repair compares all 256 allowed assignments and finds one solution: change the info, warning and light label tokens to black. Three shared token changes resolve all nine affected pairs, preserve the other 15 pairs and leave every background unchanged. The original Bootstrap theme does not have those nine failures.

## Input and output

The JSON plan names opaque six-digit sRGB tokens, their fixed current values, up to 12 explicit alternatives and a positive priority. Name the token pair and its intended rule for each stated interface state. Supported text minima are 4.5:1 and 7:1 for ordinary text and 3:1 and 4.5:1 for large text; 3:1 is available for declared non-text interface contrast. Choose the applicable role, font classification, state and exceptions yourself. The solver does not choose colors outside the proposed set. It minimizes priority-weighted squared differences in sRGB bytes, not a perceptual or brand suitability metric. Feasibility uses exact unrounded floating-point ratios; rounded printed values are for review. A 100,000-combination guard prevents unbounded search.

Exit 0 is a passing configured set or a proposed repair whose configured checks all pass. Exit 3 reports a hold or an unsatisfiable plan; exit 2 rejects unsupported input. Review the JSON proposal before applying changes and verify rendered content separately. No gradients, opacity, anti-aliasing, text overlays, dynamic themes or general WCAG compliance are evaluated.

## Sources

Contrast rules: [W3C WCAG 2.2, contrast minimum](https://www.w3.org/TR/WCAG22/#contrast-minimum), [contrast enhanced](https://www.w3.org/TR/WCAG22/#contrast-enhanced), [non-text contrast](https://www.w3.org/TR/WCAG22/#non-text-contrast), and [relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance). The release includes exact [compiled Bootstrap v5.3.3 CSS](https://raw.githubusercontent.com/twbs/bootstrap/v5.3.3/dist/css/bootstrap.css) and its upstream MIT license. Full source SHA-256 18a105d7cb38e01e5ed0ca255c092992a2e211b39594a7fa57262bfc6fc4ea9c. The exact fixtures are independently replayed from this pinned file. Tests include a separate 45-digit Decimal calculation and independent enumeration of the proposed repair candidates.

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. PaletteAssist source MIT. No trained model or registered model change.

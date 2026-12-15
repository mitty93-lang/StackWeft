# Static rule coverage

- `duplicate-id` and `broken-reference`: make referenced IDs unique and use same-document fragment targets. The scanner decodes percent-encoded fragment text and checks the documented ID/IDREF subset.
- `label-target` and `missing-input-name`: associate explicit native labels with a unique labelable control, or wrap one control in a descriptive native label. See W3C [H44](https://www.w3.org/TR/WCAG-TECHS/H44). Placeholders do not count as names.
- `missing-image-alt`: supply an informative alternative for meaningful images and empty alt for decorative images. See W3C [H37](https://www.w3.org/TR/WCAG-TECHS/H37). This test checks presence, not suitability.
- `missing-link-name`: supply descriptive content text or explicit candidate name. See W3C [H30](https://www.w3.org/TR/WCAG-TECHS/H30).
- `missing-button-name`: use text, meaningful native input defaults, image alt, or explicit name. See W3C [H91](https://www.w3.org/TR/WCAG-TECHS/H91).

The algorithm uses explicit HTML semantics and selected ARIA relationships. It recognizes title as a name candidate and direct text from uniquely referenced elements, but it does not implement the full [Accessible Name and Description Computation](https://www.w3.org/TR/accname-1.2/). Mixed-content and malformed pages can parse differently in browsers. Reports are diagnostic artifacts, not accessibility certificates.

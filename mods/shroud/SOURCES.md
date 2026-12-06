# shroud: third-party code

## @noble/hashes 2.4.0 (MIT)

shroud's keyed fingerprint (HMAC-SHA-256, `hmacSha256` in `hooks/shroud-logic.ts`) uses WebCrypto
when the engine offers `crypto.subtle.importKey` and `sign`. The mod engine today offers only
`crypto.subtle.digest`, so there it uses this library's `hmac(sha256, key, message)` instead.

- Package: `@noble/hashes`, version 2.4.0, MIT licence (`hooks/vendor/noble-hashes/LICENSE`).
- Upstream: https://github.com/paulmillr/noble-hashes
- Pin: the npm tarball's integrity, `sha512-X5XaVWZIBCT7HHZGm5I7ZQXDwLG+bGXuSrMQAW+7Zvl87h1kmc1ZB1VSRJcpUfoUrGQp4Fkoxm5kZ+Ms+aW+eA==`.
  It matches the registry's `dist.integrity` for 2.4.0 and the tarball that was vetted. The pin is
  this integrity, not a git commit: an npm tarball carries no commit, and the owner ruled
  (2026-12-06) that the integrity stands in for it.
- Vetting: package.json has no dependencies and no install scripts; the five files below hold no
  network call (their only URLs are in comments).
- The only change: each of the five `.ts` files from `src/` gets one first line,
  `// @ts-nocheck`, because `claude plugin validate --strict` type-checks every file the hooks
  module imports and upstream does not build under its stricter settings. Nothing else is edited,
  import paths included. `tools/test_vendor_pins.py` checks each file's vendored sha256, and that
  removing that first line gives back the upstream bytes, so any other edit fails CI.

| File | upstream sha256 | vendored sha256 |
|---|---|---|
| hmac.ts | 74a1ac9f74e3cb97076665c6deada914c3b8e3d645fc65e7e64b71b6d43728fe | 31148d20ffb78dfa8f19ed05710c8180390208d012408008a510d4bfa651ea51 |
| sha2.ts | 27447d36015d30a97dbe68a08978af65094208ba6f093d9197785105d95c20bc | 4b043b9c602ab86d354835dfbe91474a39c496cbf436ffda73a428738a042f96 |
| _md.ts | d469c5ca7f638b0ec14df23acd9e631f7f04592bfb8cdd7a13918f178ebeb19d | 80f604e7f76eb49725ce907a2972fdce79ef5f7dd6a832c652210619edf9f960 |
| _u64.ts | 3dd3e0a061dfedf2fd3a0c622e746b2927c141dcde8045e5f7cbc5df0b758a74 | 66cc0d059fcbb9620bb0b0882e81ceba716776f7aa15beef89446891e995ad90 |
| utils.ts | df2e7c132fb6c451c792dd32dc8a7643de449bcb7782f50fd23664696fbc5962 | 66059d8d0233c9f9498223d374a13641d9002dc3331cdc574708326a1970fcb7 |
| LICENSE | 4f221aee6e072336700c408c68ab3b96a3fc09f6aebe6f48f1bd99e5ef13faec | 4f221aee6e072336700c408c68ab3b96a3fc09f6aebe6f48f1bd99e5ef13faec |

To update: fetch the new tarball with `npm pack`, check its integrity against `npm view`, vet it,
copy the same five files and LICENSE, add the one header line, then update this table and the
pins in the test together.

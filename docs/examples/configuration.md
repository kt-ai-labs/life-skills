# Discovery Configuration Example

> Example for an initial run only. Values in square brackets are placeholders, not real household data. This is a draft of the user-facing message and an editable configuration file; the final schema and storage path have not yet been decided.

## Scenario

- Phase 0.1 is complete and established the supply address and consumption basis from documents.
- No Discovery configuration has been saved yet.
- The draft below becomes the input configuration for Phase 1 after review and an explicit `Continue`.

## Message to the User

Phase 0.1 is complete. There is no saved Discovery configuration yet, so I have prepared an initial draft based on the documents and the standard settings.

**Information from the documents**

- Supply point: `[street, house number, postal code, city]` — `[document name and date]`.
- Consumption: `[X kWh/year]` — `[invoice and billing period]`.

**Sources and rules**

- **Consumer guidance:** At the start of Phase 1, I will check current, accessible guidance from Verbraucherzentrale and Stiftung Warentest on tariff selection, contract terms, provider risks, and comparison portals. Where useful, I may supplement it with Finanztip material. I will note source dates and explain how relevant guidance affects the search strategy and filters.
- **CHECK24 and Verivox:** I will compare offers separately and keep separate provider lists. I will use customer/provider ratings without confusing them with ratings for individual tariffs.
- **Ratings on CHECK24, Verivox, and Trustpilot:** A provider needs at least **1,000 reviews** on a platform. The initial minimum average rating is **4.3/5 on each platform**. A provider passes this average-rating rule if at least one usable platform rates it at 4.3 or higher; a lower score on another platform does not exclude it by itself.
- **Negative reviews:** If one- and two-star reviews together account for **20% or more** on any usable platform, the provider is excluded. If a platform does not show a star breakdown at all, I will warn you and disregard that platform's provider list for this run, then continue with the other sources. A provider found on another platform may remain a candidate. If the breakdown is missing only for one provider, I will omit that provider's data from that platform only.
- **Finanztip Stromvergleich:** I will check whether the provider is listed. Absence will be a warning, but will not automatically exclude the provider.
- **Trustpilot:** I will check it separately after comparing offers on CHECK24 and Verivox.
- **Stiftung Warentest, Verbraucherzentrale, Finanztip, Web Search, and Reddit:** I will use these as leads for checking specific providers. A mention or report alone will not automatically exclude a provider without corroboration.

There are no saved personal preferences or exclusions yet. You can add them in ordinary text or by voice.

If this looks right, reply `Continue`. If you want to change anything, list the corrections and I will update the configuration and show it again. Phase 1 will not start until you explicitly reply `Continue`.

## Example Editable File

The configuration file is saved in the user's private working folder. It retains the settings and links to supporting documents so the user can review or edit them before the search and between runs.

```markdown
# Discovery Configuration

Status: Draft — awaiting user confirmation
Created: Phase 0.2

## Supply Point

- Address: [street, house number, postal code, city]
- Source: [document name, date, page or section]

## Consumption Basis

- Annual consumption: [X kWh/year]
- Source: [invoice name, billing period, calculation basis]

## Sources and Default Settings

- Verbraucherzentrale and Stiftung Warentest: At the start of Phase 1, check current guidance on tariff selection, contracts, provider risks, and comparison portals; Finanztip may be used as an optional supplement. Record source dates and how the guidance affects the strategy and search filters.
- CHECK24: Compare offers; keep a separate list of provider/customer ratings
- Verivox: Compare offers; keep a separate list of provider/customer ratings
- Trustpilot: Check provider ratings separately after CHECK24 and Verivox
- Minimum provider review count: 1,000 on each rated platform
- Minimum average provider/customer rating: 4.3/5 on each platform
- Average-rating rule: at least one usable platform must meet or exceed 4.3/5
- One- and two-star exclusion: 20% or more on any usable platform
- Missing star breakdown: warn, exclude that platform from screening for the current run, and continue with the other sources; a provider found elsewhere may remain a candidate
- Finanztip Stromvergleich: check whether the provider is listed; absence is a warning, not an exclusion
- Stiftung Warentest, Verbraucherzentrale, Finanztip, Web Search, Reddit: leads about specific providers to verify; one lead alone does not automatically exclude a provider

## User Preferences and Overrides

- Provider or brand exclusions: none saved yet
- Other user preferences: none saved yet
```

The file becomes the confirmed configuration only after the user approves it. Later changes preserve the original standard assessment and record user overrides separately.

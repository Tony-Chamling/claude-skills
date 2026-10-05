export const meta = {
  name: 'india-edge-primary-source-sweep',
  description: 'Verify every number in the playbook India layer + gold/ETF cost and tax against primary sources; second-check every correction',
  phases: [
    { title: 'Verify', detail: '8 claim groups, two at a time' },
    { title: 'Confirm', detail: 'independent re-check of every proposed correction' },
  ],
}

const RULES = `Rules for this check:
- PRIMARY sources only as evidence: SEBI circulars/press releases (sebi.gov.in), NSE/BSE circulars and official pages (nseindia.com, nsearchives.nseindia.com, bseindia.com), Income Tax Act / CBDT / Finance Act text (incometaxindia.gov.in, indiacode.nic.in), CBIC/GST notifications, RBI, niftyindices.com methodology documents, the broker's OWN charges page (zerodha.com/charges) for broker charges, peer-reviewed papers for research claims.
- Fetch the real page with WebFetch (or curl via Bash with a browser user-agent if WebFetch is blocked). Search snippets are NOT evidence - a past sweep found 6 wrong facts in snippets.
- Quote at most a short phrase (<15 words) per claim as evidence.
- Today is 2026-10-05. Rules change: report the value IN FORCE TODAY and its effective date.
- If you cannot verify a claim from a primary source, mark it unverified. Never fill a gap from memory.
- This is for an Indian cash-equity (delivery) investor. Do not add options/F&O trading advice.`

const ITEM = { type: 'object', properties: {
  claim: { type: 'string' },
  status: { type: 'string', enum: ['confirmed', 'corrected', 'unverified'] },
  correct_value: { type: 'string', description: 'the value in force today, with effective date' },
  source_url: { type: 'string' },
  fetched: { type: 'boolean' },
  quote: { type: 'string' },
  note: { type: 'string' },
}, required: ['claim', 'status', 'correct_value', 'source_url', 'fetched'] }
const GROUP_SCHEMA = { type: 'object', properties: { claims: { type: 'array', items: ITEM }, extra_findings: { type: 'array', items: { type: 'string' } } }, required: ['claims'] }
const CONFIRM_SCHEMA = { type: 'object', properties: {
  agrees_with_correction: { type: 'boolean' },
  value_in_force: { type: 'string' },
  source_url: { type: 'string' },
  fetched: { type: 'boolean' },
  quote: { type: 'string' },
  reason: { type: 'string' },
}, required: ['agrees_with_correction', 'value_in_force', 'source_url', 'fetched', 'reason'] }

const GROUPS = [
  { key: 'costs', claims: [
    'Equity delivery brokerage at Zerodha is Rs 0',
    'STT on equity delivery is 0.1% on BOTH buy and sell',
    'NSE transaction charge on equity cash is 0.00307% of turnover (another tool of ours uses 0.00297% - which is in force today?)',
    'SEBI turnover fee is Rs 10 per crore',
    'Stamp duty on equity delivery is 0.015% on the BUY side only',
    'GST is 18% on (brokerage + SEBI fee + transaction charges)',
    'Zerodha DP charge on a delivery sell is Rs 15.34 per scrip per day (flat, any quantity), including GST',
    'Short-term capital gains on listed equity (Sec 111A) are taxed at 20% for transfers on/after 23 July 2024 (was 15%)',
    'Long-term capital gains on listed equity (Sec 112A) are 12.5% above an annual exemption of Rs 1.25 lakh, holding > 12 months',
  ] },
  { key: 'settlement-expiry-breakers', claims: [
    'India moved to T+1 settlement as default; the move was completed in (claimed) March 2023',
    'Optional T+0 same-day settlement is live for the top 500 stocks, rolled out 100 per month from 31 January 2025; trades before ~1:30 PM settle by 4:30 PM',
    'Since 1 September 2025 NSE weekly index expiry is Tuesday, BSE Sensex weekly expiry is Thursday, and NSE monthly expiry is the last Tuesday',
    'Market-wide index circuit breakers trigger at 10%, 15% and 20% moves of Nifty 50 or Sensex, halting all equity and equity-derivative trading for time-of-day dependent durations',
  ] },
  { key: 'surveillance', claims: [
    'ST-ASM Stage I raises margin to 50% (or existing if higher, capped at 100%); ST-ASM Stage II raises margin to 100%',
    'GSM / ESM stages impose trade-for-trade, narrowed price bands, periodic call auction and in severe stages trading only once a week',
    'T2T (trade-to-trade) segment membership is reviewed every 15 days (fortnightly)',
    'NSE placed 19 securities under ST-ASM Stage I effective 16 April 2026',
    '27 stocks had T2T / band rules revised effective 8 June 2026',
  ] },
  { key: 'disclosure-results-pledge', claims: [
    'Listed companies must publish quarterly results within 45 days of quarter end, and annual (Q4) results within 60 days (SEBI LODR Reg 33)',
    'Listed companies must give prior intimation of a board meeting that will consider financial results (claimed: 7-14 days in advance). What does SEBI LODR Reg 29 actually require today?',
    'Promoters must disclose reasons for encumbrance once it crosses 20% of total share capital or 50% of promoter holding',
    'Roughly 300 listed companies exceed that pledge threshold and about 60 have pledged over 99% of promoter holding (find any primary/exchange data; else unverified)',
    'Results-season order is reliable: IT companies report first (within ~15 days), banks in weeks 2-4, infra and capital goods last (weeks 4-6) - is there any primary or data-based support?',
  ] },
  { key: 'sebi-fo-studies', claims: [
    'SEBI study: FY22-FY24, 93% of individual F&O traders lost money, aggregate losses over Rs 1.8 lakh crore',
    'SEBI study: the worst 3.5% (~4 lakh traders) lost an average Rs 28 lakh each over three years including costs',
    'SEBI FY25 update: ~91% of individual F&O traders lost money; net losses Rs 1.05 lakh crore, up 41% year on year',
    'Unique individual F&O traders fell from 61.4 lakh (Q1 FY25) to 42.7 lakh (Q4 FY25) after SEBI October 2024 curbs',
  ] },
  { key: 'indices-research', claims: [
    'Nifty200 Momentum 30 methodology: universe Nifty 200, 30 stocks, score from 6-month and 12-month price returns each divided by daily price volatility, modified free-float weighting with a 5% stock cap, rebalanced semi-annually in June and December',
    'An NSE research paper on Indian stock market seasonality found limited monthly seasonality; December is strong (Nifty 50 averaging ~+3.10% since 2002) and January shows a statistically significant negative return for Nifty 50 and Bank Nifty',
    'Academic work (e.g. Garg & Varshney 2015) confirms medium-term momentum in Indian equities',
    'Backtests show pure momentum in India around 14% CAGR with a -70% maximum drawdown, and an anti-speculation turnover filter improves it to ~18% CAGR with -62% drawdown (find the actual source; else unverified)',
  ] },
  { key: 'delivery-data', claims: [
    'NSE publishes per-stock daily deliverable quantity and delivery % (e.g. DELIV_QTY / DELIV_PER in the full bhavcopy / security-wise delivery file) free',
    'NSE security-wise delivery archives go back to 1994',
    'A Python package installable as `pip install bhavcopy` exists for downloading NSE bhavcopy (check PyPI)',
    'getbhavcopy.com is a free GUI downloader that includes delivered quantity and percentage',
  ] },
  { key: 'gold-etf', claims: [
    'GST on gold coins/bars is 3% of value; making charges on jewellery attract 5% GST',
    'Physical gold: long-term capital gain after 24 months, taxed 12.5% without indexation for transfers on/after 23 July 2024; shorter holding taxed at slab rate',
    'Gold ETFs (listed on NSE): long-term after 12 months, taxed 12.5% (state the effective date of this treatment)',
    'Sovereign Gold Bonds: what is the status of NEW issuance as of 2026, and what is the tax on (a) redemption at maturity by an individual and (b) a sale on the exchange?',
    'Digital gold sold by apps is not regulated by SEBI (find the SEBI caution/press release and date)',
    'BIS hallmarking (HUID) - is it mandatory for gold coins/bullion sold by jewellers, or only for jewellery/artefacts?',
  ] },
]

const results = []
for (let i = 0; i < GROUPS.length; i += 2) {
  const pair = GROUPS.slice(i, i + 2)
  const done = await parallel(pair.map(g => async () => {
    const r = await agent(`${RULES}\n\nVerify each claim below. For each: status confirmed / corrected / unverified, the value in force today with its effective date, the primary source URL you fetched, and a short quote.\n\nClaims (group: ${g.key}):\n${g.claims.map((c, k) => `${k + 1}. ${c}`).join('\n')}\n\nAlso list in extra_findings anything an Indian delivery investor's checklist must know that these claims miss (short, sourced).`,
      { label: `verify:${g.key}`, phase: 'Verify', schema: GROUP_SCHEMA })
    if (!r) return { group: g.key, claims: [], error: 'agent failed' }
    const out = []
    for (const c of r.claims) {
      if (c.status !== 'corrected') { out.push({ ...c, confirmation: null }); continue }
      const v = await agent(`${RULES}\n\nAn earlier checker says this claim is WRONG and proposes a correction. Independently check it from a primary source YOU fetch. Be adversarial: try to show the correction is itself wrong or out of date. Default to agrees_with_correction=false if you cannot confirm it from a fetched primary source.\n\nOriginal claim: ${c.claim}\nProposed correct value: ${c.correct_value}\nTheir source: ${c.source_url}`,
        { label: `confirm:${g.key}`, phase: 'Confirm', schema: CONFIRM_SCHEMA })
      out.push({ ...c, confirmation: v })
    }
    return { group: g.key, claims: out, extra: r.extra_findings || [] }
  }))
  results.push(...done.filter(Boolean))
  log(`groups done: ${results.length}/${GROUPS.length}`)
}
return results
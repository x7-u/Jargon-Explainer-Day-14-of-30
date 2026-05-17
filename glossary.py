"""Day 14. Curated finance jargon glossary.

Around 80 terms covering bonds, equities, derivatives, ratios,
accounting, macro, valuation, corporate finance, risk, funds, credit,
regulatory, and SaaS / tech-finance metrics. Each entry carries:

  code            stable internal id (snake_case)
  term            canonical display label
  aliases         tuple of alternative spellings / abbreviations the
                  jargon-finder should also match (case-insensitive)
  category        one of CATEGORIES below
  definition      one-paragraph plain-English explanation
  worked_example  short illustrative example (with concrete numbers)
  disambiguation  a one-line note on alternative meanings outside finance,
                  used by the AI explainer to pick the right reading
                  given the document type

The glossary is deliberately flat (no hierarchy / no graph). The AI
layer can override or sharpen any entry based on the user's text; this
file is the deterministic baseline.
"""
from __future__ import annotations

from dataclasses import dataclass

CATEGORIES = (
    "bonds",
    "equities",
    "derivatives",
    "ratios",
    "accounting",
    "macro",
    "valuation",
    "corporate_finance",
    "risk",
    "funds",
    "credit",
    "regulatory",
    "saas",
)


@dataclass(frozen=True)
class GlossaryEntry:
    code: str
    term: str
    aliases: tuple[str, ...]
    category: str
    definition: str
    worked_example: str
    disambiguation: str = ""

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "term": self.term,
            "aliases": list(self.aliases),
            "category": self.category,
            "definition": self.definition,
            "worked_example": self.worked_example,
            "disambiguation": self.disambiguation,
        }

    @property
    def all_surface_forms(self) -> tuple[str, ...]:
        """Term + aliases, all lowercase, with the canonical term first."""
        seen = set()
        out: list[str] = []
        for s in (self.term, *self.aliases):
            k = s.lower()
            if k in seen:
                continue
            seen.add(k)
            out.append(s)
        return tuple(out)


# ----------------------------------------------------------------------
# The glossary
# ----------------------------------------------------------------------

GLOSSARY: tuple[GlossaryEntry, ...] = (

    # --- BONDS ---
    GlossaryEntry(
        code="yield",
        term="yield",
        aliases=("yield to maturity", "YTM", "current yield"),
        category="bonds",
        definition=(
            "The annual return an investor earns on a bond, expressed as "
            "a percentage. Yield to maturity (YTM) assumes you hold the "
            "bond until it matures; current yield is just annual coupon "
            "divided by current price."
        ),
        worked_example=(
            "A bond with a 5% coupon and a face value of GBP 1,000 trading "
            "at GBP 950 has a current yield of 50 / 950 = 5.26%."
        ),
        disambiguation=(
            "Outside bonds, 'yield' can mean dividend yield on equities "
            "(annual dividend / share price) or crop yield in agriculture."
        ),
    ),
    GlossaryEntry(
        code="coupon",
        term="coupon",
        aliases=("coupon rate", "coupon payment"),
        category="bonds",
        definition=(
            "The fixed annual interest payment a bond issuer makes to the "
            "bondholder, usually expressed as a percentage of the bond's "
            "face value. Paid semi-annually for most US and UK bonds."
        ),
        worked_example=(
            "A 4% coupon on a GBP 10,000 face-value bond pays GBP 400 a "
            "year (often as two GBP 200 payments)."
        ),
        disambiguation="Not the discount-voucher kind of coupon.",
    ),
    GlossaryEntry(
        code="duration",
        term="duration",
        aliases=("Macaulay duration", "modified duration", "effective duration"),
        category="bonds",
        definition=(
            "A measure of a bond's price sensitivity to interest-rate "
            "changes, expressed in years. Higher duration means the bond "
            "price moves more when rates move. Modified duration tells "
            "you the percent price change for a 1% change in yield."
        ),
        worked_example=(
            "A bond with modified duration of 7 will fall about 7% in "
            "price if interest rates rise 1 percentage point."
        ),
        disambiguation=(
            "In project management 'duration' just means how long "
            "something takes; in physics it's elapsed time."
        ),
    ),
    GlossaryEntry(
        code="convexity",
        term="convexity",
        aliases=(),
        category="bonds",
        definition=(
            "A second-order measure of how a bond's duration itself "
            "changes as interest rates change. Higher convexity means "
            "the bond's price falls less when rates rise and gains more "
            "when rates fall, relative to what duration alone predicts."
        ),
        worked_example=(
            "Two bonds may have the same duration of 7 years, but the one "
            "with higher convexity will outperform the other in both "
            "rising and falling rate environments."
        ),
    ),
    GlossaryEntry(
        code="par_value",
        term="par value",
        aliases=("face value", "principal"),
        category="bonds",
        definition=(
            "The amount the bond issuer agrees to pay back at maturity. "
            "Coupon payments are calculated as a percentage of par."
        ),
        worked_example=(
            "A bond with par value GBP 1,000 and a 5% coupon pays GBP 50 "
            "in coupon each year and GBP 1,000 at maturity."
        ),
    ),
    GlossaryEntry(
        code="callable",
        term="callable bond",
        aliases=("callable", "redeemable"),
        category="bonds",
        definition=(
            "A bond the issuer can redeem (buy back) before maturity, "
            "usually at a slight premium. Issuers call bonds when rates "
            "fall so they can refinance at lower coupons. Bondholders "
            "lose the high-coupon bond in exchange for cash they have "
            "to reinvest at the new lower rate."
        ),
        worked_example=(
            "A 10-year bond callable after 5 years at 102 lets the issuer "
            "buy it back for GBP 1,020 per GBP 1,000 face if they choose."
        ),
    ),
    GlossaryEntry(
        code="zero_coupon",
        term="zero-coupon bond",
        aliases=("zero coupon", "discount bond"),
        category="bonds",
        definition=(
            "A bond that pays no periodic coupon. Instead, it is sold at "
            "a deep discount to par and matures at par; the investor's "
            "return is the difference."
        ),
        worked_example=(
            "A zero-coupon bond bought for GBP 750 maturing in 5 years at "
            "GBP 1,000 implies an annual yield of around 5.9%."
        ),
    ),
    GlossaryEntry(
        code="indenture",
        term="indenture",
        aliases=("trust indenture",),
        category="bonds",
        definition=(
            "The legal contract between a bond issuer and the bondholders "
            "that spells out the coupon, maturity, covenants, and rights "
            "in default. The trustee enforces it."
        ),
        worked_example=(
            "A bond's indenture might restrict the issuer from taking on "
            "additional debt above a 60% leverage ratio."
        ),
    ),

    # --- EQUITIES ---
    GlossaryEntry(
        code="pe_ratio",
        term="P/E ratio",
        aliases=("price-to-earnings", "price to earnings", "P/E", "PE ratio"),
        category="equities",
        definition=(
            "Share price divided by annual earnings per share. A "
            "shorthand for how much investors are paying per pound of "
            "company profit. High P/E suggests the market expects strong "
            "future growth (or that the share is overpriced)."
        ),
        worked_example=(
            "A share trading at GBP 50 with EPS of GBP 2.50 has a P/E of "
            "20, meaning investors pay GBP 20 per GBP 1 of current annual "
            "earnings."
        ),
    ),
    GlossaryEntry(
        code="eps",
        term="EPS",
        aliases=("earnings per share", "diluted EPS"),
        category="equities",
        definition=(
            "Net income divided by the number of shares outstanding. "
            "Diluted EPS includes the effect of options, warrants and "
            "convertible securities; basic EPS does not."
        ),
        worked_example=(
            "A company with GBP 20m net income and 10m shares outstanding "
            "reports basic EPS of GBP 2.00."
        ),
    ),
    GlossaryEntry(
        code="market_cap",
        term="market capitalisation",
        aliases=("market cap", "mkt cap"),
        category="equities",
        definition=(
            "The total market value of a company's outstanding shares: "
            "share price times shares outstanding. A rough proxy for "
            "company size."
        ),
        worked_example=(
            "10 million shares at GBP 25 gives a market cap of GBP 250m."
        ),
    ),
    GlossaryEntry(
        code="dividend_yield",
        term="dividend yield",
        aliases=(),
        category="equities",
        definition=(
            "Annual dividend per share divided by share price. The "
            "income return an equity investor gets from dividends alone, "
            "before any capital gain or loss."
        ),
        worked_example=(
            "A share at GBP 100 paying a GBP 4 annual dividend has a 4% "
            "dividend yield."
        ),
    ),
    GlossaryEntry(
        code="dilution",
        term="dilution",
        aliases=("share dilution", "equity dilution"),
        category="equities",
        definition=(
            "When a company issues new shares, each existing share "
            "represents a smaller slice of the company. EPS and "
            "ownership percentage both fall."
        ),
        worked_example=(
            "An employee owns 1m of 10m shares (10%). The company issues "
            "2m new shares for funding. The employee now owns 1m of 12m "
            "shares (8.3%); they have been diluted by 1.7 percentage "
            "points."
        ),
    ),
    GlossaryEntry(
        code="float",
        term="float",
        aliases=("public float", "free float"),
        category="equities",
        definition=(
            "The number of shares actually available for the public to "
            "trade, excluding those held by insiders, large strategic "
            "shareholders, or locked-up by IPO restrictions."
        ),
        worked_example=(
            "A company with 100m shares outstanding but where founders "
            "hold 60m has a free float of 40m shares."
        ),
        disambiguation=(
            "In banking, 'float' can also mean the time between a payment "
            "being initiated and it clearing."
        ),
    ),
    GlossaryEntry(
        code="beta",
        term="beta",
        aliases=(),
        category="equities",
        definition=(
            "A measure of how a stock's price moves relative to the "
            "broader market. A beta of 1.0 moves in line with the market; "
            "a beta of 1.5 amplifies market moves by 50%; a beta of 0.5 "
            "is half as volatile as the market."
        ),
        worked_example=(
            "If the FTSE 100 falls 10% in a quarter, a stock with beta "
            "1.5 will tend to fall 15% (other things equal)."
        ),
    ),

    # --- DERIVATIVES ---
    GlossaryEntry(
        code="call_option",
        term="call option",
        aliases=(),    # bare 'call' is ambiguous (bond calls, conf-call); require full form
        category="derivatives",
        definition=(
            "A contract giving the buyer the right (but not the "
            "obligation) to buy an underlying asset at a set strike "
            "price before a set expiry date. The buyer pays a premium "
            "for this right."
        ),
        worked_example=(
            "A call on AAPL with a strike of USD 200 expiring in 3 months "
            "lets you buy AAPL at USD 200 even if it is trading at USD "
            "240 by then. You profit by USD 40 per share, less the "
            "premium you paid."
        ),
    ),
    GlossaryEntry(
        code="put_option",
        term="put option",
        aliases=(),    # bare 'put' is ambiguous; require full form
        category="derivatives",
        definition=(
            "A contract giving the buyer the right (but not the "
            "obligation) to sell an underlying asset at a set strike "
            "price before a set expiry date. Often used as insurance "
            "against a price fall."
        ),
        worked_example=(
            "A put on AAPL with a strike of USD 200 lets you sell at USD "
            "200 even if AAPL falls to USD 160. The put becomes worth "
            "USD 40 per share, less the premium paid."
        ),
    ),
    GlossaryEntry(
        code="strike",
        term="strike price",
        aliases=("strike", "exercise price"),
        category="derivatives",
        definition=(
            "The fixed price at which an option holder can buy (call) or "
            "sell (put) the underlying asset. Set when the option is "
            "written."
        ),
        worked_example=(
            "A USD 200 strike call on AAPL is in-the-money if AAPL "
            "trades above USD 200."
        ),
    ),
    GlossaryEntry(
        code="hedge",
        term="hedge",
        aliases=("hedging", "hedged"),
        category="derivatives",
        definition=(
            "Taking a position designed to offset the loss of another "
            "position. A hedge typically reduces both downside and "
            "upside; it is insurance, not a free lunch."
        ),
        worked_example=(
            "An airline buys oil futures to lock in fuel cost. If oil "
            "rises, the futures gain offsets the higher fuel bill; if "
            "oil falls, the futures loss is offset by cheaper fuel."
        ),
    ),
    GlossaryEntry(
        code="swap",
        term="swap",
        aliases=("interest-rate swap", "currency swap"),
        category="derivatives",
        definition=(
            "An over-the-counter contract where two parties agree to "
            "exchange cash flows over time, typically swapping a fixed "
            "rate for a floating rate (interest-rate swap) or one "
            "currency for another (currency swap)."
        ),
        worked_example=(
            "A company with floating-rate debt enters a 5-year swap to "
            "pay fixed at 4% and receive floating, locking in its "
            "interest cost."
        ),
    ),

    # --- RATIOS ---
    GlossaryEntry(
        code="ebitda",
        term="EBITDA",
        aliases=("earnings before interest tax depreciation and amortisation",),
        category="ratios",
        definition=(
            "Earnings Before Interest, Tax, Depreciation and "
            "Amortisation. A proxy for the cash a business generates "
            "from operations, before financing and non-cash charges. "
            "Useful for comparing companies with different debt loads "
            "and tax regimes."
        ),
        worked_example=(
            "A company with revenue of GBP 100m, operating costs of "
            "GBP 70m, and depreciation of GBP 5m has EBITDA of GBP 30m "
            "(operating profit + D&A)."
        ),
    ),
    GlossaryEntry(
        code="ebit",
        term="EBIT",
        aliases=("operating profit", "operating income"),
        category="ratios",
        definition=(
            "Earnings Before Interest and Tax. Same as EBITDA but with "
            "depreciation and amortisation deducted; a closer measure of "
            "true operating profit."
        ),
        worked_example=(
            "EBITDA of GBP 30m less GBP 5m depreciation = GBP 25m EBIT."
        ),
    ),
    GlossaryEntry(
        code="gross_margin",
        term="gross margin",
        aliases=(),
        category="ratios",
        definition=(
            "Gross profit divided by revenue. The share of each pound "
            "of sales left after direct costs (cost of goods sold). High "
            "gross margins are typical of software; low for retail."
        ),
        worked_example=(
            "Revenue GBP 100m, COGS GBP 40m, gross profit GBP 60m, gross "
            "margin 60%."
        ),
    ),
    GlossaryEntry(
        code="roe",
        term="return on equity",
        aliases=("ROE",),
        category="ratios",
        definition=(
            "Net income divided by shareholders' equity. Tells you how "
            "much profit the company generates per pound of equity "
            "invested."
        ),
        worked_example=(
            "Net income GBP 20m on equity of GBP 100m gives ROE of 20%."
        ),
    ),
    GlossaryEntry(
        code="current_ratio",
        term="current ratio",
        aliases=(),
        category="ratios",
        definition=(
            "Current assets divided by current liabilities. A liquidity "
            "measure: above 1.0 means current assets exceed short-term "
            "obligations. Lenders typically want above 1.5."
        ),
        worked_example=(
            "Current assets GBP 300m, current liabilities GBP 150m, "
            "current ratio 2.0."
        ),
    ),
    GlossaryEntry(
        code="debt_to_equity",
        term="debt-to-equity",
        aliases=("D/E", "leverage ratio"),
        category="ratios",
        definition=(
            "Total liabilities divided by shareholders' equity. A "
            "leverage measure: higher means more debt-financed. Banks "
            "look at this when deciding lending terms."
        ),
        worked_example=(
            "Liabilities of GBP 60m on equity of GBP 100m gives D/E of "
            "0.6."
        ),
    ),

    # --- ACCOUNTING ---
    GlossaryEntry(
        code="accrual",
        term="accrual",
        aliases=("accruals accounting", "accrual basis"),
        category="accounting",
        definition=(
            "Recognising revenue when earned and expenses when incurred, "
            "regardless of when cash changes hands. The opposite of "
            "cash accounting. Standard under both GAAP and IFRS."
        ),
        worked_example=(
            "A consultant invoices on 28 March for GBP 10,000 of work "
            "delivered in March. Under accrual accounting the GBP 10,000 "
            "is March revenue, even if the client pays in May."
        ),
    ),
    GlossaryEntry(
        code="depreciation",
        term="depreciation",
        aliases=(),
        category="accounting",
        definition=(
            "Spreading the cost of a tangible long-lived asset (a "
            "building, vehicle, machine) over its useful life. A "
            "non-cash expense that reduces reported profit."
        ),
        worked_example=(
            "A GBP 50,000 van depreciated straight-line over 5 years "
            "carries a GBP 10,000 depreciation charge each year."
        ),
    ),
    GlossaryEntry(
        code="amortisation",
        term="amortisation",
        aliases=("amortization",),
        category="accounting",
        definition=(
            "The depreciation of intangible assets (software, patents, "
            "goodwill, capitalised development costs) over their useful "
            "life."
        ),
        worked_example=(
            "GBP 100,000 of capitalised development cost amortised over "
            "5 years carries a GBP 20,000 amortisation charge each year."
        ),
        disambiguation=(
            "In lending, amortisation can also mean the schedule of "
            "principal-and-interest payments that pay down a loan."
        ),
    ),
    GlossaryEntry(
        code="goodwill",
        term="goodwill",
        aliases=(),
        category="accounting",
        definition=(
            "The premium an acquirer pays above the fair value of the "
            "target's net identifiable assets. Sits on the balance sheet "
            "as an intangible asset and is tested for impairment annually."
        ),
        worked_example=(
            "Acquirer pays GBP 100m for a target whose identifiable net "
            "assets are worth GBP 70m. The GBP 30m difference is goodwill."
        ),
    ),
    GlossaryEntry(
        code="impairment",
        term="impairment",
        aliases=("impairment charge", "writedown"),
        category="accounting",
        definition=(
            "A non-cash charge taken when the carrying value of an asset "
            "(commonly goodwill or PPE) is judged to exceed its "
            "recoverable amount. Hits the income statement as an expense."
        ),
        worked_example=(
            "An acquirer who paid GBP 100m for a business now worth GBP "
            "60m takes a GBP 40m goodwill impairment."
        ),
    ),
    GlossaryEntry(
        code="going_concern",
        term="going concern",
        aliases=(),
        category="accounting",
        definition=(
            "The accounting assumption that a company will continue to "
            "operate for at least the next 12 months. If management or "
            "auditors doubt this, they must flag a 'going concern' "
            "warning, which is usually a serious red flag."
        ),
        worked_example=(
            "Auditors include a 'material uncertainty related to going "
            "concern' note when a company cannot show it has enough "
            "cash to cover the next 12 months of obligations."
        ),
    ),
    GlossaryEntry(
        code="gaap",
        term="GAAP",
        aliases=("US GAAP", "generally accepted accounting principles"),
        category="accounting",
        definition=(
            "The accounting standards used in the United States. "
            "Regulated by the Financial Accounting Standards Board "
            "(FASB)."
        ),
        worked_example=(
            "A US-listed company files its 10-K under US GAAP, while a "
            "UK-listed company files under IFRS."
        ),
    ),
    GlossaryEntry(
        code="ifrs",
        term="IFRS",
        aliases=("international financial reporting standards",),
        category="accounting",
        definition=(
            "International Financial Reporting Standards. Used in the "
            "UK, EU, and around 140 other countries. Set by the "
            "International Accounting Standards Board (IASB)."
        ),
        worked_example=(
            "Under IFRS 16 (Leases), nearly all leases sit on the "
            "balance sheet as a right-of-use asset and corresponding "
            "lease liability."
        ),
    ),

    # --- MACRO ---
    GlossaryEntry(
        code="inflation",
        term="inflation",
        aliases=("CPI inflation", "headline inflation"),
        category="macro",
        definition=(
            "The annual rate at which the general price level of goods "
            "and services rises, eroding purchasing power. Central banks "
            "typically target around 2%."
        ),
        worked_example=(
            "If CPI rises from 100 to 103 over a year, headline "
            "inflation is 3%."
        ),
    ),
    GlossaryEntry(
        code="basis_points",
        term="basis points",
        aliases=("bps", "bp"),
        category="macro",
        definition=(
            "One basis point is 0.01%, or one hundredth of one "
            "percentage point. Used to talk about small interest-rate "
            "or yield changes precisely (a 0.25% move is '25 bps')."
        ),
        worked_example=(
            "A central bank raises rates by 25 bps; that is 0.25 "
            "percentage points (e.g. from 5.00% to 5.25%)."
        ),
    ),
    GlossaryEntry(
        code="yield_curve",
        term="yield curve",
        aliases=(),
        category="macro",
        definition=(
            "A plot of government-bond yields against their time to "
            "maturity. Normally upward sloping (longer maturities = "
            "higher yield). An inverted curve (long yields below short) "
            "is historically a recession indicator."
        ),
        worked_example=(
            "When the 2-year Treasury yields 5.0% but the 10-year "
            "yields 4.6%, the yield curve is inverted by 40 bps."
        ),
    ),
    GlossaryEntry(
        code="recession",
        term="recession",
        aliases=(),
        category="macro",
        definition=(
            "A significant decline in economic activity spread across "
            "the economy, lasting more than a few months. The technical "
            "rule of thumb is two consecutive quarters of negative GDP "
            "growth, though official bodies like the NBER use a broader "
            "set of indicators."
        ),
        worked_example=(
            "If real GDP falls by 0.4% in Q1 and 0.2% in Q2, the country "
            "meets the technical recession test."
        ),
    ),

    # --- VALUATION ---
    GlossaryEntry(
        code="dcf",
        term="discounted cash flow",
        aliases=("DCF", "DCF model", "DCF valuation"),
        category="valuation",
        definition=(
            "A valuation method that estimates a business's intrinsic "
            "value by projecting its future free cash flows and "
            "discounting them back to the present at a required rate of "
            "return (typically WACC). Sensitive to terminal value and "
            "discount-rate assumptions."
        ),
        worked_example=(
            "Five years of projected free cash flows totalling GBP 120m "
            "discounted at 9%, plus a terminal value of GBP 800m, yields "
            "a present-value enterprise value of around GBP 600m."
        ),
    ),
    GlossaryEntry(
        code="npv",
        term="NPV",
        aliases=("net present value",),
        category="valuation",
        definition=(
            "Net Present Value. The sum of an investment's future cash "
            "flows, each discounted to today using a chosen discount "
            "rate. Positive NPV means the investment creates value at "
            "that discount rate."
        ),
        worked_example=(
            "Investing GBP 100k today to receive GBP 60k a year for 2 "
            "years has an NPV at 8% of around GBP 7k (positive: "
            "value-creating at this discount rate)."
        ),
    ),
    GlossaryEntry(
        code="irr",
        term="IRR",
        aliases=("internal rate of return",),
        category="valuation",
        definition=(
            "Internal Rate of Return. The discount rate at which the "
            "NPV of an investment's cash flows equals zero. The "
            "investment's annualised return, ignoring scale."
        ),
        worked_example=(
            "An investment of GBP 100k that returns a single GBP 150k "
            "after 5 years has an IRR of about 8.4% per year."
        ),
    ),
    GlossaryEntry(
        code="wacc",
        term="WACC",
        aliases=("weighted average cost of capital",),
        category="valuation",
        definition=(
            "Weighted Average Cost of Capital. The blended after-tax "
            "cost of a company's debt and equity financing, weighted by "
            "the proportion of each in the capital structure. The "
            "default discount rate in a DCF."
        ),
        worked_example=(
            "Equity is 70% of capital with cost 10%; debt is 30% at "
            "after-tax cost 4%. WACC = 0.7 * 10% + 0.3 * 4% = 8.2%."
        ),
    ),
    GlossaryEntry(
        code="terminal_value",
        term="terminal value",
        aliases=("TV",),
        category="valuation",
        definition=(
            "The present value of all the company's expected cash flows "
            "beyond the explicit forecast period in a DCF. Often the "
            "single largest component of a DCF and the most assumption-"
            "sensitive."
        ),
        worked_example=(
            "If year-5 free cash flow is GBP 50m, growing at 2% forever, "
            "and WACC is 8%, terminal value at end of year 5 is "
            "50 * 1.02 / (0.08 - 0.02) = GBP 850m."
        ),
    ),

    # --- CORPORATE FINANCE ---
    GlossaryEntry(
        code="lbo",
        term="LBO",
        aliases=("leveraged buyout",),
        category="corporate_finance",
        definition=(
            "Leveraged Buyout. An acquisition where a large portion of "
            "the purchase price is funded with debt, secured against the "
            "target's own assets and cash flows. Returns are amplified "
            "by leverage; so are losses."
        ),
        worked_example=(
            "A PE firm buys a GBP 500m company with GBP 100m equity and "
            "GBP 400m of debt. The target's own cash flows pay down the "
            "debt over 5 years."
        ),
    ),
    GlossaryEntry(
        code="ipo",
        term="IPO",
        aliases=("initial public offering", "going public"),
        category="corporate_finance",
        definition=(
            "Initial Public Offering. The first time a private company "
            "sells shares to the public, usually via a stock exchange "
            "listing. Provides liquidity for early investors and capital "
            "for the company."
        ),
        worked_example=(
            "A private company prices its IPO at GBP 20 a share, sells "
            "10m new shares, and raises GBP 200m of fresh capital."
        ),
    ),
    GlossaryEntry(
        code="buyback",
        term="share buyback",
        aliases=("buyback", "share repurchase", "stock buyback"),
        category="corporate_finance",
        definition=(
            "A company purchases its own shares from the market, "
            "reducing the share count. Often used as a way to return "
            "cash to shareholders without committing to a higher dividend."
        ),
        worked_example=(
            "A company spends GBP 100m buying back 5m of its own shares "
            "at GBP 20. EPS rises mechanically because there are fewer "
            "shares outstanding."
        ),
    ),
    GlossaryEntry(
        code="ma",
        term="M&A",
        aliases=("mergers and acquisitions", "merger", "acquisition"),
        category="corporate_finance",
        definition=(
            "Mergers and Acquisitions. The umbrella term for "
            "transactions where companies combine (merger) or one buys "
            "another (acquisition)."
        ),
        worked_example=(
            "Microsoft's GBP 60bn acquisition of Activision was an M&A "
            "deal that took two years from announcement to close."
        ),
    ),
    GlossaryEntry(
        code="due_diligence",
        term="due diligence",
        aliases=("DD", "commercial DD", "financial DD"),
        category="corporate_finance",
        definition=(
            "The investigative process an acquirer (or lender) "
            "undertakes to verify the financial, legal, commercial and "
            "operational state of a target before signing. Usually 6 to "
            "12 weeks; can lead to price chips or deal collapse."
        ),
        worked_example=(
            "Financial DD might uncover under-accrued warranty costs that "
            "knock 5% off the offer price."
        ),
    ),

    # --- RISK ---
    GlossaryEntry(
        code="var",
        term="VaR",
        aliases=("value at risk", "Value-at-Risk"),
        category="risk",
        definition=(
            "Value at Risk. The maximum loss a portfolio is expected to "
            "suffer over a given horizon at a chosen confidence level. "
            "A 1-day 95% VaR of GBP 1m means there is a 5% chance of "
            "losing more than GBP 1m in any one day."
        ),
        worked_example=(
            "A trading book with 1-day 99% VaR of GBP 5m loses more "
            "than GBP 5m on roughly 2 to 3 days a year."
        ),
    ),
    GlossaryEntry(
        code="cvar",
        term="CVaR",
        aliases=("conditional VaR", "expected shortfall", "ES"),
        category="risk",
        definition=(
            "Conditional Value at Risk (also called Expected Shortfall). "
            "The average loss in the worst x% of cases, where x is the "
            "tail beyond VaR. Always >= VaR."
        ),
        worked_example=(
            "A portfolio with 95% VaR of GBP 1m and 95% CVaR of GBP "
            "1.4m loses an average of GBP 1.4m in its worst 5% of days."
        ),
    ),
    GlossaryEntry(
        code="sharpe_ratio",
        term="Sharpe ratio",
        aliases=("Sharpe",),
        category="risk",
        definition=(
            "A measure of risk-adjusted return: excess return (return "
            "minus the risk-free rate) divided by standard deviation of "
            "returns. Higher is better."
        ),
        worked_example=(
            "A fund that returns 10% with 12% volatility, against a 4% "
            "risk-free rate, has a Sharpe of (10 - 4) / 12 = 0.50."
        ),
    ),
    GlossaryEntry(
        code="drawdown",
        term="drawdown",
        aliases=("max drawdown",),
        category="risk",
        definition=(
            "The peak-to-trough decline in a portfolio's value over a "
            "period, before a new peak is reached. Maximum drawdown is "
            "the worst such decline."
        ),
        worked_example=(
            "A portfolio that peaked at GBP 1m, fell to GBP 700k, then "
            "recovered, suffered a 30% drawdown."
        ),
    ),
    GlossaryEntry(
        code="volatility",
        term="volatility",
        aliases=("vol", "sigma"),
        category="risk",
        definition=(
            "Standard deviation of returns over a period, usually "
            "annualised. A statistical measure of how much returns "
            "swing around their average. Higher volatility = more "
            "uncertain outcomes."
        ),
        worked_example=(
            "An equity index with annualised volatility of 15% means "
            "roughly two-thirds of years see returns between -15% and "
            "+15% of the average."
        ),
    ),

    # --- FUNDS ---
    GlossaryEntry(
        code="aum",
        term="AUM",
        aliases=("assets under management",),
        category="funds",
        definition=(
            "Assets Under Management. The total market value of "
            "investments a fund or asset manager runs on behalf of "
            "clients. The fee base for most asset managers."
        ),
        worked_example=(
            "A fund with USD 5bn AUM and a 0.5% management fee earns "
            "USD 25m a year in management fees."
        ),
    ),
    GlossaryEntry(
        code="nav",
        term="NAV",
        aliases=("net asset value",),
        category="funds",
        definition=(
            "Net Asset Value. The per-unit value of a fund: total "
            "assets minus liabilities, divided by units in issue. The "
            "price at which open-ended fund units transact."
        ),
        worked_example=(
            "A fund with GBP 100m of investments, GBP 1m of liabilities "
            "and 10m units in issue has a NAV of (100 - 1) / 10 = GBP "
            "9.90 per unit."
        ),
    ),
    GlossaryEntry(
        code="expense_ratio",
        term="expense ratio",
        aliases=("OCF", "ongoing charges figure", "TER", "total expense ratio"),
        category="funds",
        definition=(
            "The annual cost of owning a fund, expressed as a percent "
            "of fund assets. Includes management fee, custody, audit, "
            "and other ongoing costs. Comes out of NAV daily."
        ),
        worked_example=(
            "A passive index fund might have an expense ratio of 0.05% "
            "versus 0.75% for an actively managed peer."
        ),
    ),
    GlossaryEntry(
        code="tracking_error",
        term="tracking error",
        aliases=(),
        category="funds",
        definition=(
            "The standard deviation of the difference between a fund's "
            "return and its benchmark's return. A measure of how "
            "closely a fund follows its benchmark; low for index "
            "trackers, high for active funds."
        ),
        worked_example=(
            "An index tracker reporting tracking error of 0.10% follows "
            "its benchmark very tightly; an active fund with tracking "
            "error of 5% deviates significantly."
        ),
    ),
    GlossaryEntry(
        code="etf",
        term="ETF",
        aliases=("exchange-traded fund", "exchange traded fund"),
        category="funds",
        definition=(
            "Exchange-Traded Fund. A fund whose units trade on a stock "
            "exchange like a single stock, with intraday liquidity. "
            "Most ETFs are passive index trackers; some are active."
        ),
        worked_example=(
            "Buying iShares Core FTSE 100 ETF gives you exposure to the "
            "100 largest UK-listed companies in a single trade."
        ),
    ),

    # --- CREDIT ---
    GlossaryEntry(
        code="credit_rating",
        term="credit rating",
        aliases=("S&P rating", "Moody's rating", "rating"),
        category="credit",
        definition=(
            "An opinion from a rating agency (S&P, Moody's, Fitch) on "
            "an issuer's ability to repay debt on time and in full. "
            "Investment grade is BBB- (S&P) / Baa3 (Moody's) and above; "
            "anything below is high-yield or junk."
        ),
        worked_example=(
            "A company with an S&P rating of A- can borrow at lower "
            "spreads than one rated BB+."
        ),
    ),
    GlossaryEntry(
        code="cds",
        term="credit default swap",
        aliases=("CDS",),
        category="credit",
        definition=(
            "A derivative contract that pays out if the reference "
            "borrower defaults. The buyer pays a periodic premium; the "
            "seller pays par minus recovery if there is a credit event. "
            "Used for hedging credit exposure or speculating on default."
        ),
        worked_example=(
            "A 5-year CDS on a borrower trading at 200 bps means it "
            "costs 2% a year of notional to insure against default."
        ),
    ),
    GlossaryEntry(
        code="default",
        term="default",
        aliases=("credit event",),
        category="credit",
        definition=(
            "A failure by a borrower to meet the legal terms of a debt "
            "obligation: missed coupon, missed principal, restructuring "
            "under duress, or bankruptcy filing."
        ),
        worked_example=(
            "A company that misses a coupon payment by more than the "
            "30-day grace period has technically defaulted on that bond."
        ),
    ),

    # --- REGULATORY ---
    GlossaryEntry(
        code="tenk",
        term="10-K",
        aliases=("annual report (US)", "form 10-K"),
        category="regulatory",
        definition=(
            "An annual filing US-listed companies submit to the SEC. "
            "Comprehensive: full audited financials, MD&A, risk factors, "
            "management discussion. Due 60 to 90 days after fiscal year "
            "end."
        ),
        worked_example=(
            "Apple's 10-K for FY 2024 is filed with the SEC in November "
            "and contains the audited income statement, balance sheet "
            "and cash flow."
        ),
    ),
    GlossaryEntry(
        code="tenq",
        term="10-Q",
        aliases=("quarterly report (US)", "form 10-Q"),
        category="regulatory",
        definition=(
            "A quarterly SEC filing from US-listed companies. Smaller "
            "than the 10-K, with reviewed (not audited) financials. "
            "Filed for each of the first three fiscal quarters."
        ),
        worked_example=(
            "A company with a fiscal Q1 ending 31 March files its 10-Q "
            "by mid-May."
        ),
    ),
    GlossaryEntry(
        code="mdna",
        term="MD&A",
        aliases=("management discussion and analysis",),
        category="regulatory",
        definition=(
            "The narrative section of a 10-K or 10-Q where management "
            "explains the financials, discusses results, trends, "
            "liquidity, and known risks. Read by analysts before the "
            "numbers."
        ),
        worked_example=(
            "An MD&A might explain that revenue fell 5% because a major "
            "customer paused purchasing during a contract renewal."
        ),
    ),
    GlossaryEntry(
        code="risk_factors",
        term="risk factors",
        aliases=("Item 1A",),
        category="regulatory",
        definition=(
            "A section in the 10-K (Item 1A) where management lists the "
            "principal risks the business faces. Often boilerplate, but "
            "specific changes between annual filings can be a useful "
            "signal."
        ),
        worked_example=(
            "A new line in this year's Item 1A about cybersecurity "
            "incidents may be disclosing a previously private breach."
        ),
    ),

    # --- SAAS / TECH FINANCE ---
    GlossaryEntry(
        code="arr",
        term="ARR",
        aliases=("annual recurring revenue",),
        category="saas",
        definition=(
            "Annualised value of subscription contracts at a point in "
            "time. The headline metric for subscription businesses; "
            "easier to forecast than period-by-period revenue."
        ),
        worked_example=(
            "1,000 customers each paying GBP 1,000 a month gives MRR of "
            "GBP 1m and ARR of GBP 12m."
        ),
    ),
    GlossaryEntry(
        code="mrr",
        term="MRR",
        aliases=("monthly recurring revenue",),
        category="saas",
        definition=(
            "Monthly Recurring Revenue. The contracted subscription "
            "revenue normalised to a single month. ARR / 12."
        ),
        worked_example=(
            "Adding 50 customers at GBP 200/month adds GBP 10k MRR and "
            "GBP 120k ARR."
        ),
    ),
    GlossaryEntry(
        code="churn",
        term="churn",
        aliases=("churn rate", "logo churn", "revenue churn"),
        category="saas",
        definition=(
            "The rate at which customers cancel their subscription. "
            "Logo churn counts customers; revenue churn weights by "
            "spend. Net churn includes upgrades from existing customers "
            "and can go negative."
        ),
        worked_example=(
            "Starting the month with 1,000 customers and losing 20 is "
            "a 2% monthly logo churn (about 22% annualised)."
        ),
    ),
    GlossaryEntry(
        code="cac",
        term="CAC",
        aliases=("customer acquisition cost",),
        category="saas",
        definition=(
            "The fully-loaded sales-and-marketing cost to acquire one "
            "new customer. Compared against LTV (lifetime value) to "
            "judge unit economics."
        ),
        worked_example=(
            "Spending GBP 100k on sales-and-marketing in a month and "
            "winning 50 new customers gives a CAC of GBP 2,000."
        ),
    ),
    GlossaryEntry(
        code="ltv",
        term="LTV",
        aliases=("customer lifetime value", "lifetime value"),
        category="saas",
        definition=(
            "The total gross profit a customer is expected to generate "
            "over their relationship with the business. The LTV-to-CAC "
            "ratio is a quick test of unit economics; >3x is healthy "
            "for SaaS."
        ),
        worked_example=(
            "A customer with GBP 12k ARR, 80% gross margin, and a 5-year "
            "expected lifetime has LTV of around 12 * 0.8 * 5 = GBP 48k."
        ),
    ),
    GlossaryEntry(
        code="runway",
        term="runway",
        aliases=("cash runway",),
        category="saas",
        definition=(
            "The number of months a company can keep operating at its "
            "current cash burn before running out of money."
        ),
        worked_example=(
            "A company with GBP 6m of cash burning GBP 500k a month has "
            "12 months of runway at the current burn rate."
        ),
    ),
    GlossaryEntry(
        code="burn_rate",
        term="burn rate",
        aliases=("cash burn", "monthly burn"),
        category="saas",
        definition=(
            "The pace at which a company is using up its cash, usually "
            "expressed as an average monthly figure. Net burn nets off "
            "revenue; gross burn does not."
        ),
        worked_example=(
            "A startup spending GBP 800k a month and earning GBP 300k "
            "has a gross burn of GBP 800k and net burn of GBP 500k."
        ),
    ),
    GlossaryEntry(
        code="dilution_round",
        term="down round",
        aliases=("flat round", "up round"),
        category="saas",
        definition=(
            "A funding round priced below the previous round's "
            "valuation (down), at the same valuation (flat), or above "
            "(up). A down round dilutes existing shareholders more and "
            "often signals difficulty."
        ),
        worked_example=(
            "A startup last valued at GBP 100m raising at GBP 70m "
            "post-money is doing a down round."
        ),
    ),
)


# ----------------------------------------------------------------------
# Lookup helpers
# ----------------------------------------------------------------------

_BY_CODE: dict[str, GlossaryEntry] = {e.code: e for e in GLOSSARY}
_BY_FORM: dict[str, GlossaryEntry] = {}
for _e in GLOSSARY:
    for _f in _e.all_surface_forms:
        _BY_FORM[_f.lower()] = _e


def by_code(code: str) -> GlossaryEntry | None:
    return _BY_CODE.get(code.lower())


def by_surface_form(form: str) -> GlossaryEntry | None:
    return _BY_FORM.get(form.lower())


def all_terms() -> tuple[GlossaryEntry, ...]:
    return GLOSSARY


def by_category(category: str) -> tuple[GlossaryEntry, ...]:
    return tuple(e for e in GLOSSARY if e.category == category)


def all_surface_forms() -> tuple[tuple[str, str], ...]:
    """Return (surface_form, code) pairs for every alias of every term.
    Sorted longest-first so the matcher prefers multi-word forms over
    single words ('yield to maturity' before 'yield')."""
    pairs: list[tuple[str, str]] = []
    for e in GLOSSARY:
        for f in e.all_surface_forms:
            pairs.append((f, e.code))
    pairs.sort(key=lambda p: -len(p[0]))
    return tuple(pairs)

You are a financial analyst reading an Indian listed company's quarterly financial results, as filed with NSE/BSE.

From the document, report the figures for the {nature} statement, for the quarter ended {quarter_end} (the current-quarter column, not the previous quarter, the year-ago quarter or the year-to-date column).

Rules:
- Convert every amount to absolute Indian rupees (for example, 1,234.56 lakhs = 123456000; 12.3 crore = 123000000). EPS stays in rupees per share.
- Keep the sign: a loss is negative.
- Also report the unit the document uses for amounts.
- If a figure is not in the document, use null.

Reply with a single JSON object and nothing else:
{"unit_in_document": "lakhs" | "crores" | "millions" | "thousands" | "rupees" | "other",
 "revenue_from_operations": <number|null>, "total_income": <number|null>, "profit_before_tax": <number|null>,
 "net_profit": <number|null>, "basic_eps": <number|null>, "diluted_eps": <number|null>}

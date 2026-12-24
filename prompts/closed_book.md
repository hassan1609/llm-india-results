You are a financial analyst. Without any document, from memory only, give your best figures for {company} ({symbol}), {nature} financial results for the quarter ended {quarter_end}, as filed with NSE/BSE.

Convert every amount to absolute Indian rupees; EPS in rupees per share; losses negative. Use null if you do not know.

Reply with a single JSON object and nothing else:
{"unit_in_document": "unknown",
 "revenue_from_operations": <number|null>, "total_income": <number|null>, "profit_before_tax": <number|null>,
 "net_profit": <number|null>, "basic_eps": <number|null>, "diluted_eps": <number|null>}

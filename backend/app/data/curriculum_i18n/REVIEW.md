# Sinhala and Tamil lessons: what a native-speaking teacher should review

All 158 lessons (A/L Accounting, Economics, Business Studies for Grades 12 and 13, and O/L Business & Accounting) and every
module and topic name are translated. The translations were written by an AI model and checked only mechanically
(`python -m scripts.validate_translations`: same layout, same numbers, mostly in the target script). Nobody who teaches
these subjects in Sinhala or Tamil has read them yet. Please review before students rely on them.

To correct a lesson, edit its entry in the matching `<file>.<lang>.partN.json` (the key is the exact English lesson title),
then run `python -m app.seed` (or `python -m scripts.db seed`). Keep digits ASCII, and keep the `## `, `- ` and `> ` line markup.

## Terms to confirm against the Sri Lankan textbooks

### Accounting (si)
- Trial balance: ශේෂ පත්‍රය (A/L) and පරීක්ෂණ ශේෂ පත්‍රය (O/L). In everyday use ශේෂ පත්‍රය can also mean the balance sheet.
- Suspense account: අතරමැදි ගිණුම (alternatives: අවිනිශ්චිත, තාවකාලික). Drawings: ආහරණ. Imprest: ස්ථාවර අත්තිකාරම් ක්‍රමය.
- Debit and credit in prose: හර / බැර. Receivables / payables: ලැබිය යුතු දෑ / ගෙවිය යුතු දෑ.
- Appropriation account, realisation account, goodwill (ගුඩ්විල්), non-current liabilities (ස්ථිර වගකීම් vs ජංගම නොවන වගකීම්).
- Costing terms: absorption (අවශෝෂණය), allocation (ආරෝපණය), apportionment (බෙදීම), indirect method (වක්‍ර ක්‍රමය).

### Accounting (ta)
- Trial balance: சோதனை மீதி (A/L) and பரீட்சை மீதி (O/L; the two are inconsistent). Suspense account: இடைநிறுத்தக் கணக்கு.
- Drawings: எடுப்பனவுகள் / எடுப்புகள். Imprest: நிலையான முற்பணமுறை / நிலைத்தொகை. Receivables / payables wording.
- Ledger and journal: பேரேடு, நாளேடு / பொது ஏடு. Bad debts: வராக் கடன். "Voucher" and "receipt" share the word பற்றுச்சீட்டு in the O/L lessons.
- Realisation account, goodwill (நற்பெயர் மதிப்பு), sacrifice ratio, dividend (பங்கிலாபம்), "window dressing".

### Economics (si)
- Scarcity: හිඟකම. Diminishing returns: හායන ප්‍රතිලාභ. Economies of scale: පරිමාණ ලාභ (textbooks may differ).
- Merit / demerit goods: ගුණ / අගුණ භාණ්ඩ is a coinage by the translator and probably does not match the textbook. Please replace.
- Oligopoly: අල්පාධිකාරය. Price ceiling: මිල සීමාව / උපරිම මිල සීමා. Headcount ratio (ගණන් අනුපාතය) reads awkwardly.
- Deflationary / inflationary gap, leakages and injections (කාන්දුවීම් / එන්නත් කිරීම්).
- Currency is written Rs. in calculations and රු. in sentences.

### Economics (ta)
- Scarcity: அருந்தலை. Demand / supply: கேள்வி / நிரம்பல். Marginal utility: எல்லைப் பயன்பாடு. Monopolistic competition and oligopoly.
- Depreciation of assets (தேய்மானம்) versus of a currency (தேய்வு). Multiplier: பெருக்கி. Quota, tariff, crowding out, terms of trade.
- "Q squared" in the monopoly example is written Q இன் வர்க்கம்.

### Business Studies (si)
- Stakeholders: පාර්ශ්වකරුවන්. Wants: ආශා. Policy: රක්ෂණ පත්‍රය.
- Insurance terms that are the translator's own renderings: average, indemnity, proximate cause, contribution and subrogation, fidelity guarantee.
- Job / batch / flow production. Quality control and quality assurance. Skimming pricing (a weak rendering), leasing, hire purchase, gearing.

### Business Studies (ta)
- Stakeholder: பங்கீடுபாட்டாளர். Company: கம்பனி. Insurance: காப்புறுதி and related terms. Brand: வர்த்தகநாமம்.
- Skimming and penetration pricing, overdraft, gearing, margin of safety, hygiene factors.
- Avurudu is written அவுருது; the textbooks may prefer "சிங்களப் புத்தாண்டு". McGregor and Herzberg transliterations.

### General
- Fictional person and shop names are transliterated into Sinhala or Tamil script (some Tamil shop names kept in English).
- Technical terms are followed by the English term in brackets the first time they appear in a lesson.
- Some long sentences read formally or stiffly. The mix of formal and spoken verb endings in Sinhala bullet points is not consistent.
- Words such as "minus", "plus", "divided by" are written out in Tamil in worked examples and as symbols in Sinhala.

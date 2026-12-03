// Line timings in seconds on the source timeline (no cuts: all dialogue kept).
// Each line: [start, end, telugu text as spoken]
export type Line = {s: number; e: number; t: string};

export const LINES: Line[] = [
  {s: 0.62, e: 1.98, t: 'అక్కా… నా Ads కి'},
  {s: 2.48, e: 3.8, t: 'డబ్బులు ఖర్చవుతున్నాయి.'},
  {s: 4.2, e: 6.0, t: 'కానీ సరైన customers రావట్లేదు.'},
  {s: 6.52, e: 7.32, t: 'ఏం చేయాలి?'},
  {s: 7.58, e: 9.3, t: 'ముందుగా మీరు ఒక విషయం తెలుసుకోవాలి.'},
  {s: 9.54, e: 12.58, t: 'మీ Ad అందరికీ కనిపించాల్సిన అవసరం లేదు.'},
  {s: 12.98, e: 16.2, t: 'మీ product కొనగలిగే సరైన people కి కనిపించాలి.'},
  {s: 16.2, e: 18.26, t: 'దీనినే Target Audience అంటారు.'},
  {s: 18.6, e: 20.74, t: 'ఉదాహరణకి, మీకు Hyderabad లో'},
  {s: 21.1, e: 23.78, t: 'ఒక Boutique ఉందనుకోండి.'},
  {s: 24.18, e: 25.72, t: 'మీ target audience ఎవరు?'},
  {s: 26.1, e: 29.1, t: 'మీ products కొనడానికి ఆసక్తి ఉన్న people,'},
  {s: 29.4, e: 31.92, t: 'మీ business location కి దగ్గరగా ఉండే customers,'},
  {s: 32.32, e: 34.0, t: 'మీ collection కి సరిపోయే audience.'},
  {s: 34.36, e: 38.32, t: 'Meta Ads లో Location, Age, Interests లాంటి targeting options'},
  {s: 38.66, e: 40.74, t: 'ఉపయోగించి audience ని select చేయవచ్చు.'},
  {s: 41.16, e: 44.22, t: 'కానీ గుర్తుంచుకోండి… ఎక్కువ filters పెట్టడం కాదు ముఖ్యం.'},
  {s: 44.66, e: 48.42, t: 'మీ actual customers ఎవరో అర్థం చేసుకోవడం ముఖ్యం.'},
  {s: 48.72, e: 52.8, t: 'Right Audience + Right Ad = Better Chances of Getting Quality Leads.'},
  {s: 53.18, e: 56.76, t: 'మీ business కి Target Audience ఎలా select చేయాలో తెలుసుకోవాలా?'},
  {s: 57.12, e: 58.0, t: 'Comment చేయండి “AUDIENCE”.'},
  {s: 58.0, e: 59.9, t: 'Follow Jyo.analytics for practical Digital Marketing tips!'},
];

// Words highlighted in subtitles (English keywords)
export const KEYWORDS = ['Ads', 'Ad', 'customers', 'Target', 'Audience', 'audience', 'Hyderabad', 'Boutique', 'Meta', 'Location,', 'Age,', 'Interests', 'filters', 'actual', 'Right', 'Quality', 'Leads.', '“AUDIENCE”.', 'Jyo.analytics', 'Digital', 'Marketing', 'people', 'people,', 'product', 'products', 'collection', 'select', 'targeting'];

// Beats for the visuals (seconds)
export const B = {
  hook: [0.0, 4.95],
  reveal: [5.0, 10.9],
  everyone: [10.9, 12.85],
  right: [12.85, 16.2],
  target: [16.2, 18.5],
  city: [18.5, 23.95],
  who: [23.95, 25.95],
  traits: [25.95, 34.2],
  panel: [34.2, 40.95],
  filters: [40.95, 44.5],
  actual: [44.5, 48.6],
  equation: [48.6, 53.05],
  how: [53.05, 56.95],
  cta: [56.95, 60],
  // word anchors inside beats
  cards: [5.6, 6.45, 7.3, 8.15, 9.0],
  traitsAt: [26.1, 29.4, 32.32],
  panelRows: [35.0, 35.8, 36.5],
  panelSelect: [39.6],
  eqAt: [48.72, 50.3, 50.9],
  pinAt: 19.9,
  storeAt: 21.4,
};

// Hook words land on the spoken words (seconds): Ads, డబ్బులు, (ఖర్చవుతున్నాయి), కానీ, customers, రావట్లేదు
export const HOOK = {w: [1.2, 2.55, 3.1, 4.2, 4.85, 5.35], end: 5.0};

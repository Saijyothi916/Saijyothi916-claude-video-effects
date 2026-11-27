"""Edit decision list for the SQL reel: cuts, zooms, captions and sound-effect cues.

All times in this file are SOURCE times (seconds in the original recording).
build.py converts them to the edited timeline.
"""

SOURCE = 'source/VID_20261127_031017_618_bsl.mp4'
FPS = 30

# Kept speech segments (pauses and dead air between them are removed -> jump cuts).
# zoom = (start, end) scale relative to the full 9:16 frame; a change between neighbours = punch-in / out.
SEGMENTS = [
    # src_in, src_out, zoom_start, zoom_end, note
    (0.10, 4.50, 1.00, 1.06, 'hook: SQL = complicated coding? (slow push-in)'),
    (4.73, 6.97, 1.08, 1.08, 'But trust me, it is very simple (punch-in)'),
    (7.40, 11.17, 1.00, 1.00, 'small example: 100 students in your school'),
    (11.40, 14.73, 1.03, 1.03, 'names, marks, attendance in a database'),
    (14.93, 18.27, 1.00, 1.00, 'stored... now more than 90 marks'),
    (18.43, 21.00, 1.03, 1.03, 'students who scored - to find them'),
    (21.20, 23.33, 1.00, 1.00, 'no need to check each record'),
    (23.57, 26.13, 1.07, 1.07, 'just write one SQL query (punch-in)'),
    (26.33, 32.47, 1.00, 1.00, 'you get the information / retrieve data'),
    (32.67, 35.33, 1.05, 1.05, 'SQL = Structured Query Language'),
    (35.53, 39.30, 1.00, 1.00, 'this series: zero to advanced'),
    (39.47, 41.03, 1.04, 1.04, 'learn it very simply'),
    (41.17, 43.70, 1.00, 1.035, "Let's start learning SQL together (slow push)"),
]

# Captions: (src_start, src_end, text). *word* = yellow keyword. '/' forces a line break.
CAPTIONS = [
    (0.22, 1.40, 'చాలామందికి'),
    (1.45, 2.45, '*SQL* అనగానే'),
    (2.45, 4.45, 'ఏదో complicated coding / అనిపిస్తుంది'),
    (4.80, 5.75, 'But trust me,'),
    (5.78, 6.95, "it's *very simple!*"),
    (7.45, 8.60, 'ఒక చిన్న example చూద్దాం'),
    (8.85, 9.70, 'మీ school లో'),
    (9.75, 11.15, '*100 students* / ఉన్నారనుకోండి'),
    (11.48, 13.40, 'వాళ్ళ names, marks, / attendance'),
    (13.42, 14.70, 'అన్నీ ఒక *DATABASE* లో'),
    (15.05, 16.30, 'store చేశారనుకోండి'),
    (16.40, 18.25, 'ఇప్పుడు *90* marks కంటే'),
    (18.48, 19.65, 'ఎక్కువ వచ్చిన students'),
    (19.68, 20.98, 'ఎవరో తెలుసుకోవాలంటే'),
    (21.25, 22.10, 'ఒక్కొక్కరి records'),
    (22.15, 23.30, 'check చేయనక్కర్లేదు'),
    (23.62, 24.95, 'Just ఒక్క *SQL* query'),
    (24.95, 26.10, 'రాస్తే చాలు!'),
    (26.40, 28.45, 'మనకు కావాల్సిన information / వచ్చేస్తుంది'),
    (28.70, 29.90, 'అంటే *DATABASE* లో'),
    (29.92, 31.25, 'మనకు కావాల్సిన data ని'),
    (31.40, 32.45, 'retrieve చేయడానికి'),
    (32.72, 34.05, 'ఉపయోగించేదే *SQL*'),
    (34.10, 35.30, 'Structured Query Language'),
    (35.58, 36.40, 'ఈ series లో'),
    (36.45, 37.80, '*SQL* ని zero నుంచి'),
    (37.85, 39.28, '*ADVANCED* level వరకు'),
    (39.52, 41.00, 'చాలా simple గా నేర్చుకుందాం'),
    (41.22, 43.68, "Let's start learning / *SQL* together!"),
]

# Sound effects: (src_time, file, gain_dB). Only at meaningful visual moments.
SFX = [
    (1.40, 'sfx_whoosh.wav', -15),        # SQL title lands
    (5.98, 'sfx_pop.wav', -13),           # VERY SIMPLE!
    (18.76, 'sfx_ding.wav', -24),         # 90+ rows turn green
    (24.15, 'sfx_whoosh_soft.wav', -19),  # SQL query card slides in
    (26.85, 'sfx_reveal.wav', -21),       # query result reveal
    (41.22, 'sfx_closing.wav', -20),      # closing title
]

# Sample data for the on-screen table (illustrative).
STUDENTS = [('Ravi', 95, '92%'), ('Priya', 78, '88%'), ('Kiran', 92, '95%'), ('Anjali', 65, '81%'), ('Suresh', 98, '90%')]

# Key visual cues (src times, tied to the spoken words).
CUES = {
    'sql_word': 1.48, 'complicated': 2.55, 'trust_me': 4.83, 'very_simple': 6.0,
    'students100': 9.78, 'names': 11.51, 'marks': 12.35, 'attendance': 12.89, 'database': 13.44,
    'ninety': 17.05, 'green': 18.76, 'manual': 21.28, 'table_out': 23.45,
    'query_in': 24.18, 'results': 26.85, 'results_out': 28.55,
    'db_diagram': 28.73, 'data_icon': 29.97, 'retrieve': 31.46, 'diagram_out': 32.55,
    'sql_acronym': 33.62, 'structured': 34.17, 'acronym_out': 35.40,
    'series': 35.63, 'zero': 36.53, 'advanced': 37.99, 'step_by_step': 39.58, 'series_out': 41.10,
    'together': 41.27,
}

"""Edit decisions for the 'What is a Database?' reel (jyo.analyst0.1).

All times are SOURCE seconds in source/VID_20261127_163825_301.mp4.
Caption text comes ONLY from SCRIPT below (the creator's supplied script). Captions are the script
split into short phrases; build.py verifies that the phrases joined back together equal the script
exactly. Timing comes from the pauses in the recording (silence detection), not from transcription.
"""

SOURCE = 'source/VID_20261127_163825_301.mp4'
FPS = 30

# Creator's original script, verbatim.
SCRIPT = [
    'మన ఇంట్లో ఒక cupboard ఉందనుకోండి. అందులో clothes, books, documents అన్నీ separate గా arrange చేసుకుంటాం కదా?',
    'అలాగే, మన data ని కూడా ఒక organised place లో store చేసుకోవచ్చు. దాన్నే Database అంటారు.',
    'ఒక school example తీసుకుందాం.',
    'ఒక school లో hundreds of students ఉంటారు. వాళ్ల names, roll numbers, marks, attendance details అన్నీ ఒక దగ్గర organised గా store చేస్తారు.',
    'అప్పుడు అవసరమైన information ని easy గా find చేయొచ్చు.',
    'అంటే simple గా చెప్పాలంటే, data ని store చేసి, organise చేసి, అవసరమైనప్పుడు retrieve చేసుకోవడానికి ఉపయోగించే place నే Database అంటాం!',
    'Next episode లో Database లో ఉండే Table అంటే ఏంటో చూద్దాం!',
]
# The recording ends after "... place నే Database అంటాం!" (silence from 36.1 s to the end of the file),
# so the last script line is not spoken. It is shown, verbatim, as an on-screen "next episode" card.
SPOKEN_LINES = 6
TEASER = SCRIPT[6]

# Kept pieces of the take (jump cuts remove the pauses between them). No zoom anywhere.
SEGMENTS = [
    (0.86, 3.60), (3.84, 8.74), (8.95, 12.02), (12.16, 13.14), (13.33, 14.92), (15.12, 18.38),
    (18.55, 23.80), (24.22, 27.38), (27.52, 29.24), (29.40, 32.52), (32.66, 35.02), (35.15, 38.20),
]

# Synced captions: (start, end, text). *word* = yellow keyword highlight.
CAPTIONS = [
    (0.97, 1.95, 'మన ఇంట్లో ఒక'),
    (2.11, 3.50, '*cupboard* ఉందనుకోండి.'),
    (3.94, 5.79, 'అందులో *clothes,* *books,* *documents*'),
    (5.79, 8.62, 'అన్నీ *separate* గా *arrange* చేసుకుంటాం కదా?'),
    (9.05, 10.70, 'అలాగే, మన *data* ని కూడా'),
    (10.77, 11.95, 'ఒక *organised* *place* లో store చేసుకోవచ్చు.'),
    (12.26, 13.10, 'దాన్నే *Database* అంటారు.'),
    (13.43, 14.85, 'ఒక *school* *example* తీసుకుందాం.'),
    (15.24, 16.10, 'ఒక *school* లో'),
    (16.17, 18.30, '*hundreds* *of* *students* ఉంటారు.'),
    (18.65, 19.77, 'వాళ్ల *names,* *roll* *numbers,*'),
    (19.77, 20.88, '*marks,* *attendance* *details*'),
    (20.88, 22.18, 'అన్నీ ఒక దగ్గర'),
    (22.18, 23.72, '*organised* గా *store* చేస్తారు.'),
    (24.33, 26.02, 'అప్పుడు అవసరమైన *information* ని'),
    (26.10, 27.15, '*easy* గా *find* చేయొచ్చు.'),
    (27.63, 29.15, 'అంటే *simple* గా చెప్పాలంటే,'),
    (29.50, 30.62, 'data ని *store* చేసి,'),
    (30.76, 31.56, '*organise* చేసి,'),
    (31.66, 33.97, 'అవసరమైనప్పుడు *retrieve* చేసుకోవడానికి'),
    (33.97, 34.95, 'ఉపయోగించే *place* నే'),
    (35.26, 36.25, '*Database* అంటాం!'),
]

# Keywords placed above and BEHIND the head (person matte in front): (start, end, word, colour)
BEHIND = [
    (0.86, 2.05, 'DATABASE?', 'white'),
    (2.11, 8.70, 'CUPBOARD', 'white'),
    (12.20, 14.92, 'DATABASE', 'yellow'),
    (15.15, 18.38, 'SCHOOL', 'white'),
    (35.20, 38.20, 'DATABASE', 'yellow'),
]

# Foreground cards / icons (chest area, never over the face): (layer, start, end, slide)
CARDS = [
    ('cupboard', 2.20, 8.70), ('item_clothes', 3.94, 8.70), ('item_books', 4.64, 8.70),
    ('item_docs', 5.27, 8.70), ('tick_arranged', 6.43, 8.70),
    ('data_messy', 9.10, 12.02), ('data_arrow_box', 10.80, 12.02),
    ('db_icon', 12.30, 14.92),
    ('school', 13.45, 18.38), ('students_1', 16.20, 18.38), ('students_2', 16.55, 18.38),
    ('students_3', 16.90, 18.38),
    ('table_frame', 18.62, 23.80), ('col_name', 18.80, 23.80), ('col_roll', 19.25, 23.80),
    ('col_marks', 19.80, 23.80), ('col_att', 20.25, 23.80), ('row_1', 20.95, 23.80),
    ('row_2', 21.30, 23.80), ('row_3', 21.65, 23.80), ('tick_stored', 22.25, 23.80),
    ('search_bar', 24.30, 27.38), ('search_result', 25.95, 27.38), ('tick_found', 26.45, 27.38),
    ('simple_badge', 27.60, 29.24),
    ('pill_store', 29.50, 35.02), ('pill_organise', 30.78, 35.02), ('pill_retrieve', 32.70, 35.02),
    ('teaser', 36.25, 38.20),
]

# Sound effects: (source time, file, gain dB)
SFX = [
    (2.12, 'whoosh', -15), (3.94, 'pop', -17), (4.64, 'pop', -17), (5.27, 'pop', -17),
    (6.45, 'ding', -19), (9.08, 'whoosh', -16), (10.80, 'pop', -17), (12.22, 'reveal', -15),
    (13.40, 'whoosh', -16), (16.20, 'pop', -18), (18.60, 'whoosh', -16), (20.95, 'pop', -20),
    (22.25, 'ding', -19), (24.28, 'whoosh', -16), (26.45, 'ding', -19), (29.50, 'pop', -17),
    (30.78, 'pop', -17), (32.70, 'pop', -17), (35.20, 'reveal', -15), (36.25, 'whoosh', -18),
]

# Prompt: the missing voice clips, in sound-alike original voices

Give the prompt below to the voice generator, with these files:

- the reference WAVs from `export_reference.py` (`reference/rink-announcer-95pc/`, `reference/ron-barr-95pc/`,
  `reference/ron-barr-segacd/`, each with its `listing.csv`)
- the four lists in `missing/`

The voices in the games belong to real people: the rink announcer, and Ron Barr. The prompt has the generator study their
clips for the style and the sound (pace, delivery, era, room, audio format) and make a new voice for each one in that
style. It does not copy who they sound like, because cloning a real person's voice needs that person's consent.

---

You are making voice clips for a fan mod of a 1990s hockey video game. There are three voice roles. For each role you get
a folder of the original game's clips as reference, and a list of new lines to record.

**The rule for every role:** make an original voice. Use the reference clips to learn the role's style and sound: its
pace, energy, pitch range, phrasing, how it ends a line, the room it was recorded in, and the old audio format. Do not
reproduce the reference speaker's own voice, timbre or identity, and do not present the result as that person. Someone who
knows the original should hear "same kind of announcer, same era, same arena", not "that's him".

## Step 1: study each role's reference clips

Listen to every clip in the role's folder (`listing.csv` gives each clip's name, length and kind). Then write a short
style sheet for the role:

- pace (words a second), pauses, and how numbers and team names are stressed
- pitch range and energy, and the difference between mid-sentence clips and sentence-ending ones
  (`.AWA` against `.HOM`, `.TEA` against `.FRM`)
- the room: an empty arena's PA echo for the rink announcer, a dry studio booth for Ron Barr. Include the length of the reverb
  tail.
- the sound of the format: sample rate, bandwidth, noise, and the grit of the old compression
- loudness: the peak and average level of the clips, so the new ones sit at the same level

The roles:

1. **Rink announcer** (`rink-announcer-95pc/`): a big-arena public-address announcer from the mid 1990s. He speaks one word
   or phrase a clip, and the game strings the clips together: "Boston goal, number 8, assisted by number 12". Clear,
   drawn-out vowels, with an echo off the building. 11025 Hz, gritty (4-bit delta).
2. **Highlights host, PC** (`ron-barr-95pc/`): a 1990s sports-TV studio host introducing highlights: "We take you now to
   ___ for highlights of the game between ___ and ___". Warm, quick and dry, with no arena echo. 11025 Hz 8-bit.
3. **Scouting-report host, Sega CD** (`ron-barr-segacd/`): the same kind of studio host reading 5 to 7 line scouting
   paragraphs about a team or a player, plus a one-line welcome. Calm, conversational and authoritative. 16276 Hz, 7-bit.

Make one voice for each role, and give each a name that is clearly not the original speaker's. Keep using the same voice
for every clip in that role. Roles 2 and 3 may share one host voice.

## Step 2: write the scouting paragraphs (role 3 only)

`ron_barr_segacd_teams.csv` rows that say "(write it)", and every row of `ron_barr_segacd_players.csv`, need a paragraph
written first. Write each one fresh, from public facts about that team or player in that season. Don't copy any text from
the game. Match the shape of the reference paragraphs:

- 40 to 80 words, in 5 to 7 lines of at most 60 characters
- a player paragraph opens with his first name, gives one or two career facts (seasons, points, awards, playing style),
  and ends with a tip for the person playing the game ("give him lots of power play time", "use him to clear the net",
  "put him on a checking line")
- a team paragraph covers the team's style that season, its strengths and weaknesses, and a tip for playing as or against it
- the welcome rows are already written: say them as given

Save the text beside each clip as `<clip>.txt`.

## Step 3: record

For every row in the four lists, record the `say` text (or your Step 2 text) as its `clip` name.

- **Rink announcer:** one word or phrase a clip, said as it is used in the `used in` column. A `.TEA` clip opens a call
  ("**Seattle** goal..."). A `.FRM` clip sits mid-sentence after "first star". A `.PEN` clip ends with the penalty
  ("...5 minutes, **fighting**"). Keep each clip as short as the old ones of its kind (0.7 to 1.7 s), with about 0.3 s of
  room echo after the word.
- **Highlights host:** `.RNK` says where the game is ("Climate Pledge Arena in Seattle"), mid-sentence. `.AWA` is
  mid-sentence. `.HOM` ends the sentence with a falling pitch.
- **Scouting host:** one clip a paragraph, read at the reference pace, with no music or effects.
- Say names the way the player or the team says them. For a hard name, check a public pronunciation (the team's
  broadcasts or the NHL's own).

## Step 4: deliver

For each clip, deliver two files:

1. `master/<clip>.wav`: 44100 Hz, 16-bit mono, clean, with the role's room sound
2. `game/<clip>.wav`: 16-bit mono at the game's rate (11025 Hz for roles 1 and 2, 16276 Hz for role 3), level-matched to
   the reference clips, with the old format's bandwidth. Don't pack it into the game's format. The mod's own tools do
   that.

Also deliver a `clips.csv` with these columns: clip, role, text said, length in seconds. And write each role's style sheet
to `style-<role>.md`.

## Step 5: check

- Play a new clip in a line between two old ones ("goal number", new team, "number 19"). It should sit at the same level,
  pace and room.
- No clip is longer than the longest old clip of its kind, except the scouting paragraphs.
- Every row of every list has a clip, and every name is spelled and said right.
- Nothing in the voices says the original announcers' names or claims to be them.

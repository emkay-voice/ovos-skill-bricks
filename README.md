# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-bricks/main/icon.png' card_color='#FFB300' width='50' height='50' style='vertical-align:bottom'/> Bricks

> **Alpha** – built and being tried out, not yet used day to day. It may
> still change a lot.

Find LEGO® bricks by voice: what a part is called, which colours it comes in,
which sets have it, and the number to look for in LEGO's Pick a Brick.
Made for [Emkay](https://emkay.ai), works on any OpenVoiceOS.

## Examples

- "I need a red two by four brick"
- "Find a dark grey one by two plate with a clip"
- "What is part 3001?"
- "What is element 300121?"
- "Which colours does part 3023 come in?"
- "Which sets have part 3001?"
- "How many parts are in set 10266?"
- "Put it on my brick list" · "I need four of those"
- "What's on my brick list?" · "Take it off my brick list" · "Clear my brick list"
- "Print my brick list" / "Make an order slip"
- "I have set 31062" · "Which sets do I have?" · "What can I build?"

## How it works

The idea first: you hold a brick in your hand, or you're missing one, and you
just ask. Emkay shows the part with its picture and colour, and the
**element number** – the number LEGO's own store and Pick a Brick use for that
part in that colour.

- **The catalogue** comes from [Rebrickable](https://rebrickable.com/downloads/)'s
  free downloads: every official set, part, colour and set inventory.
  [bricks-data](https://github.com/emkay-voice/bricks-data) rebuilds them every
  week as small files, and the skill fetches only the part or set you ask
  about, plus a small search index, and keeps them on the device.
- **Pick a Brick** has no public way in, so the skill doesn't scrape it.
  It gives you the element number to type into LEGO's store, where you see
  price and stock yourself.
- **On the screen** you see the part in the colour you asked for, with its
  element number. When a few bricks fit what you said, they're shown with
  pictures and numbers, and Bricks asks which one – say "number two", "the one
  with the clip", or tap it.
- **My brick list** keeps the bricks you need: "put it on my brick list", or
  "I need four of those". It is kept on the device, and shown with pictures.
- **The order slip** is the list on paper – each brick's picture, colour, how
  many, and the element number in big digits, with a box to tick. Have it in
  hand at the PC when ordering in Pick a Brick, or give it to a grown-up.
  Bricks sends it as `ovos.document.print`; Emkay shows a *Tap to print*
  button (the print dialog can also save it as PDF). It is also saved as
  `order-slip.html` in the skill's folder.

  <img src="https://raw.githubusercontent.com/emkay-voice/ovos-skill-bricks/main/docs/order-slip.png" alt="An order slip in Danish: four bricks with pictures, colours, element numbers, how many and a box to tick" width="560">
- **Describing a brick** works with the kind (brick, plate, tile, slope, round,
  technic …), the size ("two by four", "1 x 2") and the colour, plus a few
  features ("with a clip", "with a handle"). The words for each language are in
  [`locale/<lang>/words.json`](https://github.com/emkay-voice/ovos-skill-bricks/blob/main/locale/en-US/words.json).

- **What can I build?** Tell Bricks which sets you have ("I have set 31062"),
  and it finds sets you can (almost) build with their bricks – shown with
  pictures and how much of each you have. Children build in whatever colour
  they have, so a brick counts in any colour (Bricks says when some are in
  other colours). Pick one, and Bricks offers to put the missing bricks on
  your brick list, and hands the set to
  [Build Buddy](https://github.com/emkay-voice/ovos-skill-build-buddy)
  (`ovos.build_buddy.offer`), which turns the pages of its instructions.
  Only your rarer bricks are used to look for ideas, so it takes a handful of
  look-ups, not hundreds; parts packs, books and minifigure series are left out.

## Coming

- Loose bricks you have, and your Rebrickable collection, as a source for "what can I build?"

## Settings

- Show the element number for Pick a Brick on the screen: on/off
- Where the data comes from (bricks-data's address, if you host your own copy)

## Languages

All of Emkay's languages: Catalan, Danish, Dutch, English, French, Galician,
German, Italian, Norwegian, Portuguese (Brazil and Portugal), Basque, Spanish
and Swedish. English and Danish are written by hand; the others are machine
translated and not yet read through by native speakers – corrections are very
welcome, through [OVOS Localize](https://openvoiceos.github.io/ovos-localize/)
or as an issue here.

Each language has its own words for bricks in
[`locale/<lang>/words.json`](https://github.com/emkay-voice/ovos-skill-bricks/blob/main/locale/en-US/words.json):
the kinds of parts ("klods", "Stein", "brique"), sizes ("two by four", "zwei
mal vier", "bi bider lauko"), colours with their forms ("rot", "roten",
"rote") and features ("with a clip"). That's where most of a language's
quality lies.

Part names in Rebrickable are English. Plain bricks, plates and tiles are said
in the user's language ("en 2 gange 4 klods", "ein 2 mal 4 Stein"), colours
too; other parts keep their English name, and the screen always shows it.

## Category
**Productivity**

## Tags
#lego #bricks #rebrickable

## Questions and ideas

Ask, share an idea or show what you made in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-bricks/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.

Catalogue data from [Rebrickable](https://rebrickable.com). LEGO® is a trademark
of the LEGO Group, which does not sponsor, authorise or endorse this skill.

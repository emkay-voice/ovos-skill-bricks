# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-bricks/main/icon.png' card_color='#FFB300' width='50' height='50' style='vertical-align:bottom'/> Bricks

> **Concept** – an idea being tried out: built, but not yet used day to day.
> It may change a lot, or be dropped. Not in the Emkay store yet.

Find LEGO® bricks by voice: what a part is called, which colours it comes in,
which sets have it, and the number to look for in LEGO's Pick a Brick.
Made for [Emkay](https://emkay.ai), works on any OpenVoiceOS.

## Examples

- "What is part 3001?"
- "I need a dark grey one by two plate with a clip"
- "Which colours does the two by four brick come in?"
- "Which sets have a red two by four brick?"
- "How many parts are in set 10266?"
- "What can I build with my sets?" (with your own Rebrickable collection)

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
- **Your own collection** is optional: with your own Rebrickable API key the
  skill can read your sets and parts and tell you what you can build.
- **Pick a Brick** has no public way in, so the skill doesn't scrape it.
  It shows the element number and a link (and a QR code) to LEGO's store,
  where you see price and stock yourself.

## Settings

- Rebrickable API key (optional, for your own collection)
- Show the Pick a Brick link: on/off

## Languages

Part names in Rebrickable are English. The skill says the kind of part
(brick, plate, tile, slope …), the size and the colour in the user's language,
and shows the English name on screen.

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

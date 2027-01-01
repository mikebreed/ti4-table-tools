# TI4 Table Tools

A Claude plugin that gives each Twilight Imperium 4th Edition player private rules help and coaching, without revealing their hand to the table.

It covers the base game, Prophecy of Kings, Thunder's Edge and the Codex replacement cards. Each game can use any mix. It reads map strings from https://keeganw.github.io/ti4/.

## Install

In Claude on the web or desktop:

1. Turn on **Code execution and file creation** in **Settings > Capabilities**.
2. Open **Plugins**, choose **Add > Add marketplace**, and enter `mikebreed/ti4-table-tools`.
3. Install **ti4-private-advisor**.

Start a new chat for each game. Claude accounts are for people 18 and older.

## Updating

Change the files in `plugins/ti4-private-advisor`, raise `version` in its `.claude-plugin/plugin.json`, and push.

## Notes

Unofficial and not affiliated with or endorsed by Fantasy Flight Games. Twilight Imperium is their trademark. The rulebooks are not included; the plugin links to the publisher's copies. Tile data and layouts were checked against KeeganW/ti4 and AsyncTI4. Rules summaries are paraphrased and may contain mistakes, so check the official rules for disputes.

In Claude Code: `/plugin install ti4-private-advisor --marketplace mikebreed/ti4-table-tools`

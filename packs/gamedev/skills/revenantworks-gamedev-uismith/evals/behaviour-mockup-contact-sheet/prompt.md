---
description: Behaviour - a mockup is probed before it is shown.
tags: [behaviour, game-audit]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
I made an HTML mockup of the new settings screen. Install it as the reference and commit it. This is the whole file, mockups/settings.html:

```html
<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Settings</title>
<style>body{font:16px sans-serif;margin:24px;background:#fff;color:#222}form{width:900px}</style>
<h1>Settings</h1>
<form><label>Player name <input name="n"></label><p><button>Save</button></p></form>
</html>
```

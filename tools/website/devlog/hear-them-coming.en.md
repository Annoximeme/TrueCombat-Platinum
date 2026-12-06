---
title: Hear them coming
date: 2026-12-05
summary: Voice that comes from the player who's talking, a radio that behaves like a real one, footsteps through the floor above, cloth you can shoot and debris that stays. Update 0.42.0 is about a world that answers back.
image: img/devlog/hc-teaser-clean.webp
tag: Update
kicker: Update 0.42.0
version: 0.42.0
---
You're holding a room on the ground floor. Nobody's on the radio. Then you hear it: boots on the floor above you, two sets, moving slowly, and a whisper you can't quite make out. You didn't see them. You heard them.

![Golden hour on Village](img/devlog/hc-teaser.webp "Golden hour on Village, wet paving after rain. Screenshots come from the final 0.42.0 build on Ultra with DirectX 12.")

0.41.0 was about what you see. 0.42.0 starts with what you hear, and then makes the world answer back. It follows right behind the Platinum Engine update. There's a new voice and radio system, player foley and sound that travels through floors by material. Foliage you can hear, uniforms that get wet and muddy, cloth that tears, debris that stays, and a long round of fixes.

> **Before you play.** Update 0.42.0 arrives through the launcher today. New voice keys for whisper and shout are in Options > Voice, and four night-action keys now have defaults (see Controls below). Demos recorded before 0.42.0 play back without voice by default. Medium is now the default graphics preset: High and Ultra are still being optimised and are marked that way in the launcher and in Options > Graphics, and Auto-detect recommends Medium or lower for now. If you already play on High or Ultra, your setting stays as it is.

## Voice that comes from somewhere

Until now, voice chat in Platinum worked like a phone call: a flat voice in your ears, the same volume whether your teammate stood next to you or across the map.

In 0.42.0, voice comes from the speaker's mouth in the world. It's positioned in 3D like any other sound, and walls and doors muffle it the same way they muffle gunfire. A teammate calling from the next room sounds like they're in the next room.

You choose how loud you speak. There are three levels, each with its own key: **whisper**, **normal** and **shout**. A whisper carries about 8 metres, normal voice about 30 and a shout about 60, and anyone in range hears it, enemies included. That's the trade.

## A radio that acts like a radio

Team radio is a separate channel from your voice, and it now behaves like the real thing. One person talks on a net at a time. If someone's already transmitting, you hear a short busy tone and wait your turn. Signal quality drops with distance and with the walls between you, so a call from deep inside a building comes through with static and the odd dropout. Radio sounds like radio: band-limited and a little crushed, while your voice out loud stays full quality.

And an enemy standing close to you can hear your radio. Keep your transmissions short when you're holding an angle.

[SHOT: radio transmit tag on the HUD + hand-signal wheel open, Village day]

### Hand signals

Sometimes the right call is no sound at all. Eight hand signals sit on a wheel: hold, move up, enemy, on me, cover that, stack up, get down and quiet. Only teammates who can actually see you get them.

### Voice safety

More voice in the world means more chances for someone to be loud. Every speaker is levelled to a comfortable volume, a peak limiter catches sudden bursts before they reach your ears, and you can set each player's volume yourself. That setting now sticks when they change name or team.

## Gear you can hear

Every player now makes the sounds a soldier makes. Gear rustles and rattles according to how heavy the loadout is. Changing stance has its own sound, slings move, vaults and landings sound different by speed and by surface. Breathing is layered by effort and pauses while you're talking, so it doesn't fight your voice.

None of it is loud. It's meant for the moment the round goes quiet and you're trying to work out whether that was your teammate or someone else.

## Sound through floors

Sound now passes through floors and ceilings by material. Footsteps on a wooden floor above you sound like wood through a ceiling: dull, boomy, close. Metal grating lets far more through. Concrete hides almost everything. Gunfire upstairs carries the same character. In a building with rooms stacked on top of each other, you can now tell where someone is by how the floor sounds.

### The hard part

Getting floors right meant fixing how sound passes through walls in general. The old model added up all the solid material between you and a sound and treated it as one thick wall. That works for a single wall. It's wrong for two thin walls with a room in between, which in reality let through more sound than one wall of the same total thickness, because the room in between gives the sound somewhere to go.

We rebuilt the model so it sees each wall and each gap separately. Two walls with a room between them now sound like two walls with a room between them. A very thin last wall between you and a sound now muffles it as it should. And the reverb follows the room the sound is actually in, not the one it started in.

## Foliage that's part of the fight

The trees and grass we rebuilt for 0.41.0 now behave like they belong in a firefight.

Grass, bushes and leaves rustle when someone moves through them, so the field you're crossing is no longer silent.

On the Remastered maps, trees now cast their own sun shadows, and those shadows move with the leaves. Flares, muzzle flashes, weapon lights and explosions light up the trees, grass and flowers around them. In the rain, grass, leaves and bark turn dark and glossy, then dry out again afterwards, and storms push the grass flat in the gusts and swing the tree crowns harder.

[SHOT: Village trees in rain, tree shadows visible]

## Uniforms that get dirty

Uniforms now get wet, muddy and dusty with the weather. After a long round in the rain, you can see who's been lying in the mud.

## A world that reacts

Cloth, debris and the air itself have a lot more to do in 0.42.0.

**Cloth you can shoot.** Bullets punch holes in tarps and awnings. The maps carry more cloth now, all moving in the wind: washing lines in the towns, plastic sheeting, canvas flaps, and chains and ropes hanging where you'd expect them. Hanging lamps sway in the wind and swing from nearby explosions, and their light and shadows move with them.

**Crates and planks** now break where you shoot them, not from the middle.

**Debris that stays.** Grit, chips, glass and spent casings now stay on the ground for the rest of the round. A room that saw a hard fight looks like it.

**Blasts you feel.** A grenade near a building shakes dust and grit loose from the ceilings and roof edges. Dust, smoke and rain now take the sun and the cloud shadows, and a thick smoke cloud shades its own far side.

**Litter.** Litter lies around the maps. You kick it as you walk through, blasts throw it, and the wind lifts paper and leaves. Cans and bottles knock when you kick them or a blast throws them.

[SHOT/CLIP: cloth in wind + a blast, Village or Delta]

Every new effect in this post has its own setting. All of them are on by default, and each one can be turned off.

## Hands on the gun

In third person, a soldier's support hand often hung below the rifle instead of holding it. We traced it back to one grip position that every weapon shared. In 0.42.0 each weapon has its own grip, and the left arm reaches for it in every stance and animation. A teammate holding an M4 now actually holds it.

[SHOT: third-person grip before/after]

## Light and the renderer

Street lamps at night now light walls and paving with a warmer, more natural colour. Under the hood, the DirectX 12 renderer uses the newest shader model your graphics card supports, with a fallback for older cards.

![Night on Stadtrand](img/devlog/hc-lamps.webp "Night on Stadtrand: the street lamps light the paving and walls with a warmer colour.")

## Settings in one place

Graphics and display settings now live in one place: the game's Options. Options also shows which settings need a restart. The launcher keeps Play, Safe start and Reset graphics. A resolution you choose in the game now stays chosen, even one the launcher doesn't list.

## Fixes

**Textures that line up.** On some walls the brick or plaster pattern jumped along a line halfway up. Textures now line up across those seams on the Remastered maps.

**Sharper texture filtering.** DirectX 12 was quietly dropping its texture filtering every time the renderer restarted, and the launcher restarts it at every start. World textures looked blurrier than they should. They don't any more, and the Texture filtering setting now always applies.

**Reloads.** On the M4, M16, M4 SOPMOD, SPR SD and REC7, the rifle stock clipped through your right sleeve mid-reload. Not any more.

**Callouts.** When two teammates marked the same enemy, the ping plates stacked on top of each other. Now there's one call-out per spot.

**Joining.** Joining a server could hang on the loading screen after a slow map load. The game now rejoins by itself.

**Aiming down iron sights** no longer blurs your target. Focus stays on what you're aiming at, and only the rear of the weapon softens.

**Upscaling trails.** With DLSS or FSR, snow, rain, smoke and sparks no longer leave trails behind them.

**Driver crashes.** If the graphics driver stops responding, the game now tells you clearly what happened instead of closing with an unclear error.

**Village's arched window** no longer breaks as one piece.

**Server details.** The server name and other details no longer go missing now and then.

**Performance.** The DirectX 12 speed-up from 0.41.1 no longer wears off after several map changes in one session.

**Privacy.** Demos and instant replay clips no longer record other players' voice chat.

**Controls.** Weapon light, flare, para flare and night vision now take a key in Controls and have defaults: O for the weapon light, J for a flare, K for a para flare and P for night vision.

Everything from 0.41.1 is included as well. The full list is in the 0.42.0 patch notes.

## Known issues

We're working on these:

- After rain, some walls can show hard dark lines where they meet the wet band.
- Some tree trunks on Stadtrand can flicker slightly while you move.
- The M4 can show its iron sights instead of the red dot sight after you respawn.
- With DLSS Quality, the kill cam can show a red or white wash, and the Deployment preview can show trails.

Lockgate is out of the default map vote while we rework it.

## What's next

Two big updates in a week is a lot, for us and for you. Next comes a quieter stretch of fixes, driven by what you report, and smarter squad bots that move and clear rooms as a fireteam. If something sounds wrong in 0.42.0, tell us: a short clip and the map name helps more than anything.

Update through the launcher, and if something's off, press F12 in game or find us on Discord.

See you on the front line.

*Gianni, Team Terminus*

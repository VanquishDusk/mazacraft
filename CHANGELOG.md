# Changelog

## V28
- **No music in the Prehistoric:** only the eerie ambience plays there.
  - The biome asks for no music and sets the music volume to zero.
  - In case the game plays a track anyway, every vanilla music track is cut every
    3 seconds for players in the dimension.
  - Jukebox discs still play.
- **Fossil Portal:** the portal and its frame are now destroyed 20 seconds after you
  arrive (was 10).

## V27
- **Fossil Portal:** 10 seconds after you arrive in the Prehistoric, the whole portal is
  destroyed, bone frame and all. You have to build a new frame and light it to get home.
- **Prehistoric ambience, fixed:** you couldn't hear it before. Now a script plays it to
  each player while they're there:
  - a new eerie drone made for the mod: whistling wind over low, slowly beating tones,
    pitched so phone and tablet speakers can play it;
  - deep tones now and then;
  - far-off cave groans.

  It all stops when you leave. It's on the Ambient/Environment volume slider.

## V26
- **Prototaxites wood:**
  - **Planks:** 1 Prototaxites gives 4 planks. The textures are vanilla's oak textures,
    pixel for pixel, recoloured to the trunk's pale grey-tan.
  - **Building blocks from planks:** stairs (they turn corners), slabs (they stack into a
    double slab), fences (they connect), fence gates, doors and trapdoors. Gates, doors
    and trapdoors open and shut.
  - **Other recipes from planks:** sticks, a crafting table, a chest and bowls.
  - **Tools:** a sword, pickaxe, axe, shovel and hoe, made like wooden tools from planks
    and sticks. They're wooden tier: 59 uses, wooden mining speed, Unbreaking works.
    Their right-click uses work like vanilla's: an axe strips logs, a shovel makes paths,
    a hoe tills.
- **Fossil Portal:** 10 seconds after you arrive in the Prehistoric, the portal you came
  through shatters, with a crack of glass. The bone frame is left standing: light it
  again with flint and steel to go home.

## V25
- **Prehistoric:** the music is gone; the dimension has no music now. Instead there's an
  eerie ambience:
  - a low, slowed-down wind droning on all the time;
  - deep, dark tones now and then;
  - rare far-off cave groans, hisses and faint whispers.

  All of them are the game's own sounds, slowed down and made quieter.

## V24
- **Prototaxites:** fixed the foot pieces on the east and west sides, and the corners,
  which were mirrored. They sat on the outer edge of their block facing away from the
  trunk; now they hug the trunk. Block models mirror left and right, and the pieces
  hadn't been flipped to match.

## V23
- **Prehistoric music:** your track now plays quietly in the Prehistoric, in place of
  the vanilla music, with a short pause (15–45 seconds) between plays. It follows the
  game's Music volume slider, and has a short fade in and out.

## V22
- **Prehistoric sky, darker and moodier:**
  - The sky is now a dusky plum-grey, and the horizon a misty lavender-grey haze.
  - The vanilla white clouds are gone. Instead there's a wide layer of dark, streaky
    sunset cloud: plum-grey where it's thick and pink-peach where it thins, with faint
    peach wisps higher up.
  - The clouds stay fixed to the world and drift slowly. Each player has a still model
    parked high overhead that moves a whole cloud tile at a time, so it never shows a
    seam.
- **Dusky colours:**
  - Grass and leaves are a muted olive.
  - The Devonian plants' greens and their orange and red spore cases are toned down to
    match.
  - The low ground mist is a cool bluish white.
- **Vibrant Visuals:**
  - A much dimmer, softer sun (about a third of the old brightness) and less fill light.
  - A darker plum sky.
  - Colour grading with lower brightness and a little less saturation.
  - A bluish-white ground haze.

## V21
- **Devonian plants:** new, shaded textures. Stems are darker at the foot and lighter
  at the tips, and thicker low down with a shadow side. Spore cases are rounded, with a
  lit top and a dark underside. The club-moss leaves curl up and out, and Psilophyton
  has little spines.
- **No more flicker:** the plants use their own crossed-plane model, one face per
  plane. Before, they used the vanilla cross, whose front and back faces sat on the
  same plane and z-fought.

## V20
- **Prototaxites:** the wide feet at the base of the big trunks are now round. Before,
  they were a plus shape with notched corners, and slices of the cut-trunk rings
  showed on top. Now the corners are filled in, each foot piece follows a curve, the
  tops are bark, and the foot runs down to the ground with no blocky gaps.

## V19
- **Fossil Portal:** now one plain, still, dark green. There's no swirl and no
  animation.

## V18
- **Fossil Portal:** the swirl inside is now black and deep moss green (it was amber,
  olive and mauve), with faint pale-green flecks drifting through it. Going through, the
  screen now fades to dark green instead of amber.

## V17
The Prehistoric is now lit like the picture: one long Devonian sunset.

- **Its own sky:** the Prehistoric now has its own biome ("Devonian") all over, instead
  of borrowing the Overworld ocean's colours:
  - the sky is pink-mauve overhead;
  - the haze is a warm peach, so distant hills and Prototaxites fade into a glowing
    horizon;
  - the water is a murky green-teal.
- **Vibrant Visuals** (if you play with it on):
  - **Sun:** a low, warm sun all day, golden at noon and deep orange as it sets.
  - **Sky:** a big soft glow round the sun, and peach-orange horizons at dusk and dawn.
  - **Shadows:** filled with pink light from the hazy sky.
  - **Mist:** a rose-gold mist lies thickest close to the ground.
  - **Colour:** a slightly warm colour grade.
- **Mist:** the drifting ground mist is warmer, catching the sunset light.
- **Spawning:** with its own biome, the Prehistoric no longer spawns Overworld ocean mobs
  (zombies, drowned, cod, squid and so on). Only its own Devonian animals live there now.
- Nothing changes in the Overworld or the other dimensions.

Not yet tested in game:
- The new biome, client biome and dimension files pass the game's schemas.
- The haze and glow scripts passed the simulation, and the V16 checks were run again.
- The Vibrant Visuals light, sky, colour and mist files have no schema to check them
  against. They follow the game's documentation.

## V16
More of the Early Devonian, and the Prehistoric made to look more like the
picture: tall, smooth Prototaxites spires standing over a thick carpet of green
stems with red spore tips, with mist lying low on the ground.

- **Prototaxites, rebuilt:** the trunks are now smooth and round, not square columns.
  They taper from a broad, flared foot to a narrow rounded tip, and the bark is a soft
  mottled grey-tan. There are four sizes:
  - little **nubs**, 1 to 3 blocks, just poking up;
  - **small** ones, 4 to 7 blocks;
  - **large** ones, 8 to 13 blocks;
  - **giants**, up to 22 blocks tall.
  Three new building pieces make the shape (trunk, tip and the curved sides of the wide
  foot). They all drop the Prototaxites block when broken, so nothing is lost.
- **A thicker carpet of plants**, much denser on the plains, with two new plants:
  - **Psilophyton:** two blocks tall, branching green stems ending in drooping
    **red-orange spore cases**. This gives the plains their red haze of tips. Planting
    one grows its top half at once.
  - **Zosterophyllum:** a low tuft of stems with yellow-orange spore cases along their
    sides, also found on the shore and uplands.
- **Ground mist:** soft pale mist drifts low over the plains, marshes and water near
  you. No text on screen.
- **Trigonotarbid:** a small eight-legged arachnid, a relative of the spiders but
  without silk or venom.
  - It crouches low and still among the stems and waits, moving on only now and then.
    When a **millipede** walks by, it leaps on it and bites.
  - A millipede that rolls up in time is safe, because its armour is too hard to bite.
    The millipedes roll up when a trigonotarbid comes close.
  - It leaves players alone unless they hit it (a 1-heart bite). It sometimes drops a
    spider eye.
- **Jaekelopterus:** the giant sea scorpion, the biggest arthropod there has ever been.
  - About three blocks long, with a broad armoured body, swimming paddles, a flat
    paddle-shaped tail and two great toothed claws in front.
  - It is rare, and keeps to the bottom of the deep sea, hunting fish, trilobites and
    anyone **swimming**. Players on land are safe.
  - **Watch the claws:** when something is in front of it and in reach, it throws its
    claws wide open for a moment. That is the warning: back off. Then it lunges and
    snaps them shut, and anything still in reach takes a hard bite (3.5 hearts on
    Normal).
  - Touching it nips too. It has 50 health. It drops raw cod and bone meal.
- **Phacops:** a trilobite with big lensed eyes and a bumpy head, crawling over the sea
  floor and lagoon bottoms in small groups.
  - When the sea scorpion or another hunter comes close, or you swim up without
    sneaking, or it is hit, it **rolls up into a ball**, head shield against tail. It
    unrolls once all has been quiet. Hits glance off it while it is rolled.
  - Scoop one up with a **water bucket** (Bucket of Phacops) and let it go wherever
    you like.

Not yet tested in game. Everything above was checked in a simulation of the game's
scripting API:
- terrain and plant generation;
- spawning: every new animal in the right place, Jaekelopterus only in deep water;
- the trilobite rolling up;
- the trigonotarbid's strike;
- the sea scorpion's warning, snap, reach and targets.

All the V15 checks were run again too. The packs were also checked against the
game's schemas.

## V15
A new dimension: **The Prehistoric**, the Earth of the Early Devonian, about 410
million years ago. This was when the giant fungus *Prototaxites* stood over the very
first land plants, and the first animals were coming out of the water.

- **Fossil Portal:** build a frame of **bone blocks** just like a Nether portal (inside
  anywhere from 2x3 up to 21x21) and light it with **flint and steel** or a fire
  charge. It fills with a slow amber, olive and mauve swirl.
  - Step in and you arrive on dry, level land. The Prehistoric has a lot of shallow sea,
    so the portal looks for the nearest Prototaxites plains (up to 640 blocks away),
    otherwise the nearest dry land. A matching portal is built where you land, with a
    floor under it, and the two are linked for the way back.
  - Two portals built close together in the Overworld share the one on the other side
    rather than building a second on top of it.
  - The Prism Portal to the Rainbow Dimension works exactly as before. A frame that mixes
    bone blocks and crying obsidian lights neither.
- **The land:**
  - Low **coastal plains** with braided rivers, lagoons and shallow pools; **marshes**
    of mud and moss; a shallow **sea** with sand, gravel and clay beaches; worn **red
    uplands** of Old Red Sandstone (red sandstone and red, brown and orange terracotta
    in waving beds, showing on every steep slope); and bare stony **peaks**.
  - No trees, no grass and no flowers yet: the ground is bare soil, mud and moss.
  - **Prototaxites** (new block): tall grey-tan trunks with rounded caps, from 2 to 16
    blocks tall. The big ones have flared, buttressed bases. They stand alone and in
    groves, most thickly on the plains. Break them to collect the block (it sounds like
    a fungus stem, which it was).
  - **The first land plants** (new blocks): **Cooksonia** (little forked green stems
    with orange spore tips), **Rhynia** and the club-moss **Asteroxylon**, in patchy
    carpets over the plains and marshes. They can be picked and planted on dirt, grass,
    mud, moss, clay, sand or gravel.
  - **Hot springs:** steaming pools with white sinter rims (calcite) and rings of
    orange, yellow and green microbial mats round them. These are like the springs that
    made the Rhynie chert, where these plants were found fossilised.
  - Ores are all there, but there's little coal: the great coal forests were still a
    hundred million years away.
- **Air:** a soft mauve haze hangs over the land while you're there (a fog, gone
  when you leave), with spores drifting by and steam rising off the springs. No text
  on screen.
- **Pneumodesmus:** a small millipede, the oldest animal known to breathe air (its
  fossil shows the breathing holes along its sides). It ambles among the plants of the
  plains and marshes.
  - Walk up to it (or let a mob near it) and it **rolls up into a flat spiral**. It
    stays rolled until all has been quiet for about 4 seconds, then unrolls. Sneak up
    on it and it carries on walking.
  - While rolled up, hits glance off its armour (a quarter of the damage).
  - Hit it and it lets off a **puff of sour musk**: whoever hit it, if close by, goes
    queasy (nausea) for a few seconds.
- **Cephalaspis:** an armoured jawless fish. It has a flat bony shield shaped like a
  horseshoe over its head, with horns trailing back from the corners and its eyes close
  together on top, and a scaly body ending in an upturned tail.
  - Small groups keep near the bottom of lagoons, rivers and pools, and every so often
    stop to **grub in the mud**, nose down, in little clouds of silt.
  - They dart away from you unless you sneak, and from big hunters.
  - Scoop one up with a **water bucket** (Bucket of Cephalaspis) and let it go wherever
    you like; a released one stays for good. Drops raw cod and sometimes bone meal.
- Animals are kept topped up near each player in the Prehistoric: a few millipedes on
  the plains and marshes, and groups of Cephalaspis in the water.

Not yet tested in game: everything above was checked in a simulation of the game's
scripting API (portal travel both ways, landing spots, terrain, spawning and both
animals' behaviour), and the packs were checked against the game's schemas.

## V14
Two new golems that help you: the Lantern Golem and the Amethyst Golem. Like the
Hay and Dirt Golems, each has its own body (not the iron golem's) and is textured
with the game's own block textures.

- **Lantern Golem**: a stocky cave companion of cobbled deepslate, with a lantern for a
  head and a glowing magma "furnace heart" in its chest.
  - **Build it:** stack **two cobbled deepslate** blocks on their own (nothing next to
    them) and put a **lantern** on top. Use a **soul lantern** instead for a blue
    soul-fire golem.
  - It is **tame to whoever built it** and follows you like a pet. Right-click it with
    an empty hand to make it sit and wait; do it again to make it follow. If it falls
    far behind, it teleports to you.
  - **It carries its light with it:** everything round it is lit as it walks (light
    level 15, or 10 for a soul lantern), so mobs can't spawn next to you in a cave.
    The light goes with it and leaves nothing behind.
  - **Torch trail:** give it torches (right-click with torches, soul torches or copper
    torches). Wherever it's dark underground, with no light nearby, it plants one on
    the floor, against a wall where it can. You get a trail of torches leading back
    out. It never places them out in the open air.
  - **Ore sense:** now and then it stops, points at the best ore within about 6 blocks,
    even through rock, and sends sparks from its lantern to it. Diamonds come first,
    then emeralds, gold, lapis, redstone, iron, copper and coal. It won't keep pointing
    at a vein it has already shown you.
  - Right-click it with **coal** or **charcoal** to heal it. A wild one (from a spawn
    egg) is tamed with coal.
  - It doesn't burn and isn't hurt by lava. When it dies it drops its lantern and any
    torches it was carrying.
- **Amethyst Golem**: a geode giant that guards your base. It has a crust of smooth
  basalt, a calcite layer, and an amethyst heart showing through its cracked-open
  chest. Amethyst clusters grow from its shoulders, back and head.
  - **Build it:** stack **two amethyst blocks** on their own and place an **amethyst
    cluster** on top.
  - It stands guard round the spot where it was built. A lead moves its post: wherever
    you let it go becomes its new post. If it strays, it walks back.
  - **Alarm:** when a hostile mob comes within 16 blocks, its heart and eyes light up and
    it rings like a struck geode. It keeps chiming while trouble is about, so you can
    hear mobs coming.
  - **Shard throw:** it hurls amethyst shards at hostile mobs it can see, up to 14
    blocks away. It won't fire through walls, and its shards never hurt players, pets,
    villagers or other golems.
  - **Resonance slam:** when mobs crowd round it, a creeper gets close, or something
    hits it, it slams the ground. The shockwave hurts and throws back every hostile mob
    nearby, and creepers get blasted away before they can blow up. Each slam shatters
    one of the clusters on its back. They grow back one every 30 seconds, and with none
    left it can't slam, so you can see how many slams it has left.
  - Right-click it with an **amethyst shard** to heal it and grow a crystal at once.
  - It leaves endermen, piglins, zombified piglins and the warden alone.
- No text on screen: everything is shown with animations, light, particles and sounds.
- Both have spawn eggs in Creative.

## V13
Three animals from the ancient seas: the Endoceras, the Tully Monster and Dinomischus.
Each one behaves the way the fossils suggest it lived.

- **Endoceras** (deep and normal oceans, not frozen ones; rare, one at a time):
  - A giant nautiloid with a long, straight, banded shell and a ring of ten tentacles.
  - **Slow and level:** it hangs level just above the sea floor and drifts slowly, the
    way its ballasted shell kept it. Its tentacles sway as it goes.
  - **Ambush hunter:** it hunts fish, squid, glow squid and Tully Monsters. When its
    bite lands, its tentacles flare, lunge and wrap round the prey. It holds the prey
    at its beak and bites it every half second.
  - **Players:** it leaves you alone unless you attack it. Then it can grab you too:
    you are pulled to its beak, slowed and bitten. Hit it to break free, or get
    knocked far enough away.
  - **Jet escape:** like a nautilus it swims by jet. When you break free, when it is
    badly hurt, or sometimes when it is hit, it pulls in its head and shoots
    backwards, shell first, in three pulses, trailing bubbles from its siphon.
  - Drops a nautilus shell sometimes (more with Looting).
- **Tully Monster** (rivers, swamps, mangrove swamps, warm and lukewarm oceans; small
  groups):
  - A yellow, mottled swimmer with its eyes on the ends of a long bar, a long trunk
    with a toothed claw on the end, and a tail fin. Its body undulates as it swims.
  - **Feeding:** now and then it stops over sand, mud, gravel, clay or plants and probes the
    bottom with its trunk. The claw snaps shut in a puff of silt.
  - **Shy:** it schools with others and flees from players (unless you sneak), the
    Endoceras, axolotls and dolphins.
  - **Bucket:** use a water bucket on it to scoop it up. Empty the bucket to let it go;
    a Tully Monster let out of a bucket never despawns.
- **Dinomischus** (warm, lukewarm and normal ocean floors; in patches):
  - A filter feeder on a tall stalk, with a cup of reddish bracts. It is rooted to the
    sea floor and never moves.
  - **Feeding:** with its cup open, specks of marine snow drift into it.
  - **Snaps shut:** anything moving close by (a fish, a mob, a swimming player) makes
    it snap its bracts shut. A few seconds after everything is still, it slowly opens
    again. **Sneak** up to it and it stays open. A hit shuts it at once.
  - **Bucket:** scoop it up with a water bucket and plant it elsewhere (for example in
    an aquarium). A planted one never despawns.
- No text on screen: everything is shown with animations, particles and sounds.
- Spawn eggs for all three.

## V12
Fix attempt for the invisible stews and soups.

- **Stews, soups and the other new foods** (pies, fried egg, breakfast sandwich, Mystery
  Mush) were still showing up invisible, both in the inventory and in your hand.
  Their item files and textures were already correct, so this release removes every
  remaining difference between them and the Prismatic Jelly, a custom food that does
  show up in game:
  - Their item files now sit at the top of the items folder, like the jelly's,
    instead of in a `food` subfolder.
  - Their icons now sit at the top of the item textures folder, like the jelly's
    (named `mazacraft_<food>.png`), instead of in a `mazacraft` subfolder.
  - Stews no longer carry an extra "bowl" setting. The add-on's script now knows
    which foods come in a bowl, and still gives the empty bowl back when you eat one.
- Nothing else changed: same recipes, effects and pot.

## V11
The Great Pyramid, and the boss who sleeps under it: the Mummy Pharaoh.

- **The Great Pyramid** (new mega structure, deserts):
  - **Rare and alone:** pyramids are at least 1600 blocks apart, so a desert gets one
    at most. Each one also keeps well clear of oases and shrines. Only in **newly
    generated chunks**.
  - **Outside:** a huge pyramid about 80 blocks wide and 40 high. It is cased in smooth
    sandstone stairs that step up its faces, worn away in patches, with a gold
    capstone on top.
  - **Fitting the land:** it is built the same way as the oases and shrines:
    - It stands on a levelled sand plaza at the median height of the desert around it.
    - The plaza slopes back down to the dunes, and sand drifts pile up against the
      base.
    - Nothing is propped up on blocks underneath it.
    - Spots that are too bumpy, steep or wet, or too close to other buildings, are
      skipped.
  - **Inside, laid out like the real Great Pyramid:**
    - **Entrance:** high on the north face, under a chevron gable of cut sandstone.
    - **Descending Passage:** runs down through the pyramid and into the rock.
    - **Ascending Passage:** blocked by three polished granite plugs. A rough robbers'
      tunnel winds round them.
    - **Grand Gallery:** a tall gallery with a stepped, corbelled roof and the Great
      Step at its top.
    - **Queen's Chamber:** has a gabled roof and a niche.
    - **King's Chamber:** a granite chamber with an empty granite sarcophagus, behind
      a portcullis antechamber.
    - **Above the King's Chamber:** sealed relieving chambers stacked one over
      another. The top one hides a secret chest for those who dig.
    - **Air shafts:** two narrow shafts run out from the King's Chamber to the faces.
    - **The Well:** a ladder shaft that links the upper passages to the lower ones.
    - **Subterranean Chamber:** an unfinished, rough-hewn room deep in the rock, with a
      pit in its floor.
  - **The Pharaoh's Hall:** a pillared hall hidden deep under it all. Climb down the
    pit and follow the corridor out onto a balcony.
    - **Size:** 33 by 33 blocks and 20 high.
    - **Columns:** sixteen banded, painted columns with coloured capitals, and
      lanterns hanging from chains between them.
    - **Walls and ceiling:** glyph friezes on the walls, and a deep blue ceiling
      scattered with glowstone stars.
    - **Floor:** fire pits, and a grand stair down from the balcony.
    - **Dais:** at the far end it holds the sealed sarcophagus, canopic jar pedestals
      and soul-fire braziers. A false door stands behind it.
  - **Loot:**
    - Chests in the Queen's and King's chambers.
    - The secret chest in the top relieving chamber.
    - The **vault** behind the false door, which only opens when the Pharaoh is
      beaten. It holds three chests of gold, emeralds, lapis, diamonds and golden
      apples, plus dune armor trims, and maybe an enchanted golden apple.
- **Mummy Pharaoh** (new boss). It is an easy boss, made for iron gear before you take
  on the Wither. Its 150 health shows in a boss bar, and there is no other text on
  screen.
  - **Body:** its own tall, gaunt, hunched body, nothing like a zombie's.
    - **Arms:** long and bony, with bare fingers poking out of the wrappings.
    - **Headdress:** a striped gold-and-lapis nemes with a cobra on the brow, and a
      false beard.
    - **Clothes:** a broad jewelled collar, and a pleated linen kilt with a gold belt.
    - **Hands:** a crook in one hand and a flail of bandages in the other.
    - **Eyes:** one glows gold, and the other is bandaged over.
    - **Walk:** a limping shamble, with loose bandage strips trailing behind.
  - **Waking it:** come within about 11 blocks of the sarcophagus.
    - The lid cracks open block by block.
    - The Pharaoh rises from it with its arms crossed, then throws them wide.
    - Its four **canopic jars** rise out of the sand round the dais. Each has a
      different lid: human, baboon, jackal and falcon.
  - **The gimmick: the canopic jars guard it.**
    - **The shield:** golden motes stream from each jar into the Pharaoh. While they
      do, your blows glance off in gold sparks with a clank. Each intact jar soaks up
      a fifth of every hit, so with all four up it only takes a fifth of the damage.
    - **Breaking the jars:** a jar breaks in two hits with an iron sword. Each one you
      break makes the Pharaoh reel, and its bandages tear away to show the dried body
      underneath.
    - **The last jar:** with all four gone it roars, throws its arms wide, glows gold
      through the tears, and fights faster.
    - **Fire:** it is old dry linen, so fire burns it for two and a half times the
      damage, jars or no jars. The fire pits, flint and steel, lava and Fire Aspect
      all work.
  - **Attacks:**
    - **Crook swipe:** up close.
    - **Bandage lash:** it winds up, aims, and flings its bandages up to 12 blocks.
      Whoever it catches takes damage, is yanked back to its feet and slowed.
      - The aim is fixed when it winds up, so **step sideways** to dodge.
      - A column or wall in the way stops the lash short.
    - **Scarab swarm:** it raises its arms and the sand boils up round you. A moment
      later **scarabs** burst out of the floor. There are never more than six at once.
  - **Resetting:** leave the hall for 30 seconds and it lies back down, healed, with its
    jars sealed again. Die and come back for another try.
  - **Beating it:**
    - It sinks to its knees and crumbles to sand.
    - It drops the **Khopesh**, gold ingots, emeralds, golden apples and experience.
    - The false door behind the dais falls in, opening the vault.
    - It doesn't rise again.
  - **Peaceful:** in Peaceful it sleeps on.
- **Scarab** (new mob, summoned by the Pharaoh):
  - **Look:** a small dark-shelled beetle with gold edges and red eyes.
  - **Fight:** it leaps at you and bites.
  - **Lifespan:** it crumbles away after about 40 seconds, and when the Pharaoh dies.
- **Khopesh** (new weapon, the Pharaoh's drop):
  - **Blade:** a hooked bronze sword with 750 durability. It takes sword enchantments
    and is repaired with gold ingots.
  - **Hook:** it drags what it hits towards you, and sometimes slows it.
- **Command for testing:** `/function mazacraft/pyramid` builds a pyramid 80 blocks in
  front of you.
- **Spawn eggs:**
  - Scarab.
  - The Pharaoh and its jars have no eggs: they belong to the pyramid. A Pharaoh
    summoned by command just rises and fights as a plain mob, without jars.
- **Desert Shrine and Oasis:** no changes. The terrain-fitting code they share with the
  pyramid moved into its own file.

## V10
New desert content: two creatures, two structures, two items.

- **Scorpion** (new hostile mob, deserts). It is built and acts nothing like a spider:
  - **Body:** a low, flat, plated body on eight thin jointed legs, two big pincers on
    jointed arms, and a five-segment tail curled over its back. The tail ends in an
    amber venom bulb and a black stinger.
  - **Daytime ambush:** by day it digs into the sand until only the tip of its stinger
    pokes out. Walk close (about 4 blocks) and it bursts out of the sand at you.
    **Sneak** and you can creep right past. Hitting a buried scorpion also brings it out.
  - **Tail sting:** it stops, rears its tail back with the venom bulb trembling (about
    half a second), then stabs forward over its head. The sting deals damage and
    **Poison II**, and more on Hard. The wind-up is your warning: step aside or out of
    reach and the stab misses.
  - **Pincer clamp:** its melee bites can clamp on and slow you right down, and it
    follows up with the sting.
  - **Night:** it roams at night and **glows teal under the moon**, like real scorpions
    under UV light.
  - **Drops:** Scorpion Stinger (and sometimes string).
- **Antivenom** (new item):
  - Crafting: glass bottle + Scorpion Stinger + cactus (shapeless).
  - Drinking it cures poison and makes you **immune to poison for 5 minutes**. You get
    the bottle back.
- **Fennec Fox** (new animal, deserts and oases):
  - **Look:** a small golden fox with huge white-lined ears, a white muzzle and a bushy
    black-tipped tail.
  - **Rest pose:** when it sits or naps it curls up with its head on its paws and its
    tail wrapped round to its nose.
  - **Wild fennecs** are shy: they run from players who aren't sneaking. They nap
    through the hot day and hunt scorpions at night.
  - **Taming and care:**
    - Tame one with **raw rabbit**.
    - Breed tame ones with **eggs**.
    - Heal them with rabbit or chicken.
    - Use one to make it sit or stand.
  - **What a tame fennec does:**
    - **Keen ears:** when a hostile mob comes within about 14 blocks, its ears go up,
      it turns to the danger and yips. Buried scorpions count.
    - **Scorpion sniffer:** buried scorpions within about 5 blocks of it are flushed out
      of the sand, dazed (slowed and weakened). The fox then goes for them, and it
      **can't be poisoned**.
    - **Treasure digging:** every few minutes, when it stands on sand near you, it
      scrabbles at the sand and tosses you what it finds:
      - Common: bones, gold nuggets, string, rabbit hide, dead bushes.
      - Sometimes: a stinger or desert pottery sherds.
      - Rarely: emeralds, a gold ingot or a rabbit's foot.
- **Oasis** (new structure, rare in deserts):
  - **Pond:** a spring-fed pond with a sand and clay bottom.
  - **Shore:** a sandy beach with sugar cane, then a ring of grass with ferns, and 3 to 5
    leaning palm trees (jungle logs with jungle-leaf fronds).
  - **Water:** lily pads float on the deeper water.
  - **Animals:** two fennec foxes, a camel and rabbits live there.
- **Desert Shrine** (new structure, rare in deserts):
  - **Courtyard:** a half-buried sandstone ruin. A courtyard of smooth, cut and plain
    sandstone with terracotta inlays and drifted sand, inside broken walls. It has
    toppled and standing pillars and a candle-lit altar.
  - **Crypt:** stairs lead down into a crypt with a terracotta band and a cross in the
    floor. It holds decorated pots, candles, cobwebs, old bones and a **chest**:
    - Common loot: gold, emeralds, antivenom and stingers.
    - Sometimes: sherds, a diamond, a golden apple, a saddle or a name tag.
  - **Guards:** scorpions lie buried in the sand around it.
- **Fitting the land:**
  - Both structures are built into the ground where they generate, like the pillager
    cities. The spot is surveyed with plants ignored, and the site is built at the
    median ground height.
  - The ground is cut or filled with sand over sandstone, and sloped back to the dunes
    at no more than one block per block.
  - Nothing is lifted up on blocks underneath it, nothing hangs in the air, no dirt is
    left showing, and the oasis water can't leak.
  - Spots that aren't sandy desert, or are too bumpy or steep, are skipped.
  - Oases are at least 384 blocks apart, shrines 256, and any two desert sites at least
    64.
  - These are only in **newly generated chunks**.
- **Commands for testing:** `/function mazacraft/oasis` and
  `/function mazacraft/desert_shrine` build one 30 blocks in front of you.
- **Spawn eggs:** Scorpion and Fennec Fox.

## V9
Bug fixes.
- **Cooking Pot can be crafted again.** One of the pot's block states (cooking progress)
  had 17 values, and the game allows at most 16. The game threw the whole block out,
  and with it the pot item and its recipe. It now has 16. The build now refuses any
  block state with more than 16 values.
- **Pillager Cities:** the hidden spawn-marker block had the same problem (18 values),
  so city mobs and captive villagers could not spawn. Fixed (16 values).
- **Pillager Cities and golems:** they searched for blocks with a function that the
  script version this add-on uses doesn't have. The search failed quietly, so cities
  couldn't find their spawn markers or join their fences and bars, and the golems
  couldn't find crops, farmland or chests. They now use a search that this version has.
- **Stews and other new foods should show up again.** These items are now set up the
  same way as the Prismatic Jelly, a custom food that already shows up in game:
  - Stews no longer use the item setting that swaps them for a bowl. The add-on's
    script now gives the empty bowl back when you eat one, or drops it at your feet
    if your inventory is full.
  - A tag that nothing used is gone.
  - The foods are now listed under Items in the Creative inventory instead of the
    vanilla food group.
- **Savior animations:**
  - He now fights players in **Creative** too. Before, he ignored them and just stood
    idle after his entrance. In Creative he still deals no damage.
  - His pose animations now start idling straight away instead of waiting in an empty
    state until his first pose reaches the client.

## V8
- New structure: **Pillager Cities**. Very rare walled cities that generate on open land
  (plains, savanna and meadow), never two within 640 blocks of each other. They are
  meant to be hard to find, so expect to explore a lot. Only in newly generated chunks.
- **Level ground, no bare dirt:** when a city spot is first reached, the land is
  surveyed (trees and plants are ignored) and the city is built at the median ground
  height. Everything inside is cut or filled to that level, with dirt under a grass top
  and stone deeper down. Around the walls a ring of up to 14 blocks is shaped into
  grass slopes that climb or drop at most one block per block, so there are no cliffs,
  floating ledges or bare dirt walls. Where the slope ring meets steep land the step is
  faced with stone like a natural cliff. Spots that are too steep, too rough or too wet
  are skipped.
- **The city** is 87×87 blocks including the walls, on a 93×93 levelled square, with
  the land shaped out to 121×121 around it:
  - Cobblestone and dark oak **walls** with merlons and ominous banners, four
    **corner towers** and four **gatehouses** closed with fence gates (open them to get
    in; the mobs can't).
  - Stone-brick **main roads** with lamp posts crossing at a paved **plaza** with
    campfires, and gravel and path **alleys** between the plots.
  - The **keep** in the middle: three floors (a guard room, a witch's study and a
    treasury) and a roof pavilion.
  - 32 plots: **villager cages**, **fields worked by captives**, **ravager pens**, **barracks**,
    **smithies**, **storehouses**, **training yards** with targets and straw dummies,
    **watchtowers**, **tents**, a **witch's den**, **campfire squares** and houses.
- **The garrison** (none of them despawn, and nothing respawns once killed): 36
  pillagers (on the corner towers, rooftops and watchtowers and in the buildings,
  including a pillager captain in the keep's treasury), 16 vindicators, 2 witches and an
  **evoker** on the keep's roof. Five **ravagers**: two in pens and three **patrolling
  the roads with pillager riders**.
- **Captive villagers**: 17 villagers made to work for the pillagers, each locked in a
  cage with their workstation (armorer, weaponsmith, fletcher, librarian, mason,
  butcher, leatherworker, toolsmith, cleric) or penned in the fenced fields. The illagers
  leave them alone. **Use a captive** to set it free: it becomes a normal villager with
  the same job (clear out the pillagers first, or they will go after it).
- **Loot:** new keep treasury chests (emeralds, gold, diamonds, enchanted crossbows,
  books and gear, with a small chance of a totem of undying) and smithy chests (iron,
  tools, coal), plus the tent loot in houses, barracks and storehouses.
- For testing or creative worlds, `/function mazacraft/pillager_city` builds a city
  70 blocks in front of you (needs cheats).

## V7
- New Overworld boss: **Savior**, a wandering swordsman of ordinary build in a leaf hat
  (a conical nón lá with a red chin ribbon) and a blue robe with a dark sash, wielding a
  huge curved katana. He has 650 health and a boss bar. No text is shown on screen.
- **Summoning:** craft a **Lotus Lantern** and use it **outdoors in the Overworld**
  (under open sky). It fizzles anywhere else, indoors, or if he is already nearby.
  ```
  .         bamboo   .
  paper     diamond  paper
  pink dye  lantern  pink dye
  ```
  The lantern floats up into the sky, a temple bell tolls three times, leaves whirl in
  a vortex in front of you, and lightning strikes. Savior kneels where it struck, rises,
  raises his blade to the storm and the fight begins.
- **The storm:** while he fights, the sky turns to a **thunderstorm** with extra-heavy
  driving rain, wind streaks and flying leaves, a dark fog rolls in, and thunder flashes
  overhead. The wind howls and then **gusts hard enough to shove you** (and mobs) across
  the arena every few seconds; it gets stronger each phase. His robe, sash and hat
  ribbon whip in the wind.
- **His moves** (he hunts you on foot and every attack is telegraphed):
  - **Sword combo** up close: an overhead cut, a sideways cut and a rising finisher
    (four cuts in phase 3).
  - **Iaido Dash:** he crouches with the blade at his hip and a glint shows, then he
    dashes straight through you. Step to the side! (2 dashes in a row in phase 2, 3 in
    phase 3.)
  - **Gale Crescent:** a big sweeping cut that sends a wave of wind rolling along the
    ground. **Jump over it** or get out of its path (a fan of 3 waves in phase 2, two full
    rings in phase 3).
  - **Counter Stance:** he holds his blade flat in front of his face. **Don't hit him**:
    he blocks it and instantly appears behind you with a cut (arrows just glance off).
    Wait it out and he loses his footing, taking **extra damage** for a couple of seconds.
  - **Leap:** if you run, fly or pillar away, he jumps onto you; the landing spot is
    marked with a ring.
  - From **phase 2**: **Storm Call** (he raises his katana to the sky and lightning
    strikes rings marked under and around everyone a moment later) and **Gale Pull**
    (the wind drags everyone toward him for a heavy rising cut).
- **Phases:** at 2/3 and 1/3 health lightning strikes his raised blade, blasting
  everyone back, and the storm grows. In phase 3 his blade and eyes glow.
- **Death:** he drops to one knee and plants his katana. The wind dies, the rain
  stops and the sky clears, a temple bell tolls, golden sun rays break through and
  cherry petals drift around him as he glows brighter and brighter, until he scatters
  into petals and leaves on the last breath of wind.
- **Rewards:**
  - **Savior's Katana:** a strong sword (more damage than a netherite sword, 2000
    durability, enchantable like a sword, repaired with diamonds). **Use it
    (right-click)** to dash forward on a gust of wind, cutting through mobs in your path
    (3 second cooldown).
  - **Leaf Hat:** his hat, wearable as a helmet (enchantable, repaired with bamboo).
  - Diamonds, emeralds, lapis, gold, bottles o' enchanting and lots of experience.
- If everyone leaves for 20 seconds he heals, the storm ends and he waits.
- He has a spawn egg in Creative.

## V6
- Cooking revamp: a **Copper Cooking Pot**, eight stews with strong effects, and a few
  simple new foods. No text is shown on screen.
- **Copper Cooking Pot**: crafted from 5 copper ingots and a stick.
  ```
  .       stick   .
  copper  .       copper
  copper  copper  copper
  ```
  - **Fill it** with a water bucket.
  - **Add three ingredients** by right-clicking with them (a milk bucket gives the bucket
    back). The order doesn't matter.
  - **Put heat under it**: a lit campfire or soul campfire, fire, lava, a magma block, or
    a lit furnace, smoker or blast furnace. It bubbles and steams for about 8 seconds
    and turns into **3 servings** of stew.
  - **Serve** with bowls. Each serving gives a little experience.
  - Ingredients that don't make a recipe turn into 2 bowls of **Mystery Mush**.
  - Changed your mind? An **empty bucket** scoops the water back out and returns the
    ingredients. Breaking the pot also gives them back.
  - The stew rises and falls in the pot as you add water and serve it, and each dish has
    its own colour.
- **Stews** (raw or cooked meat and fish both work; potato or baked potato):
  | Dish | Ingredients | Effects |
  |---|---|---|
  | Hearty Stew | beef, potato, carrot | Health Boost (3 min), Regeneration |
  | Chicken Soup | chicken, carrot, wheat | cures poison, wither, hunger, nausea, weakness and slowness; Regeneration |
  | Fish Chowder | cod or salmon, potato, milk bucket | Water Breathing (4 min), Conduit Power (2 min) |
  | Pumpkin Soup | pumpkin, milk bucket, sugar | Absorption II (2 min) |
  | Forest Stew | brown mushroom, red mushroom, sweet berries | Night Vision (3 min), Speed (2 min) |
  | Miner's Goulash | porkchop, beetroot, potato | Haste II (3 min) |
  | Nether Chili | beef, porkchop or mutton, beetroot, blaze powder | Fire Resistance (4 min), Strength (1.5 min) |
  | Rainbow Stew | Prismatic Jelly, glow berries, sweet berries | Regeneration II, Speed, Jump Boost and Night Vision (5 min) |

  Stews fill 8-12 hunger points, stack up to 16 (vanilla stews don't stack), and give
  the bowl back when eaten. Chicken Soup and Rainbow Stew can be eaten when you're full.
- **New foods**:
  - **Fried Egg**: cook any egg in a furnace, smoker or campfire.
  - **Breakfast Sandwich**: bread + fried egg + cooked porkchop (crafting). Fills 14
    hunger points.
  - **Apple Pie**: apple + sugar + egg + wheat (crafting). Gives a short burst of Speed.
  - **Sweet Berry Pie**: 2 sweet berries + sugar + egg + wheat (crafting). Gives a short
    burst of Speed.

## V5
- Two new farm golems. Both have their own original bodies (not the iron golem's) and
  are textured with the game's own block textures, so they look like the blocks they
  are built from and follow any texture pack.
- **Hay Golem**: a scarecrow-like farmhand with a hay-bale body, straw legs, long straw
  arms ending in wheat tufts, a carved pumpkin head and a straw hat.
  - **Build it:** place a **hay bale**, then put a **carved pumpkin** (or a jack
    o'lantern, which gives it a glowing face) on top.
  - It looks after the farm within about 14 blocks of where it was built:
    - harvests ripe wheat, carrots, potatoes, beetroot, nether wart, sweet berries,
      cocoa, and pumpkins/melons grown on a stem, and **replants** them;
    - **plants seeds** on empty farmland, matching the crop growing next to it;
    - puts spare seeds in a **composter**, takes out the **bone meal** when it's ready,
      and uses it on young crops;
    - picks up crops and seeds lying around;
    - carries the harvest to the nearest **chest or barrel** (with no chest, it leaves
      the harvest in a pile at its home spot).
  - Waves at you now and then. Right-click it with **wheat** or a **hay bale** to heal
    it, or with seeds, carrots, potatoes, nether wart or bone meal to hand them over.
  - Takes double damage from fire.
- **Dirt Golem**: a stout four-legged mound of earth with a grassy back, rooted-dirt
  legs, coal eyes, a beard of hanging roots, a little red mushroom, and the sapling it
  was built with growing on its back.
  - **Build it:** stack **two dirt blocks** on their own (nothing next to them) and plant
    any **sapling** on top. Coarse dirt and rooted dirt work too.
  - It is the farm's groundskeeper:
    - **tills** dirt and grass next to the farm into farmland, as far as the water
      reaches (4 blocks, like real hydration), and **re-tills trampled farmland**;
    - collects **saplings** lying around and plants them on open ground away from the
      farm, spaced out so they can grow into trees;
    - every few minutes **burrows** into the ground and pops back up with something it
      dug up: bone meal, seeds, potatoes, carrots, clay, flint, bones, sticks,
      mushrooms, berries, nuggets, saplings, and rarely raw iron, an emerald, torchflower
      seeds, a pitcher pod or even a **sniffer egg**;
    - hands seeds, crops and bone meal to the nearest Hay Golem, and brings its other
      finds to a chest or barrel.
  - Right-click it with **bone meal** or **dirt** to heal it, or with a **sapling** to
    give it saplings to plant.
- Both golems walk around obstacles (they find a path, including steps up and down),
  stay near their home spot, can be put on a **lead** (unleashing them somewhere makes
  that their new home), and drop whatever they were carrying if they die.
- Both have spawn eggs in Creative.

## V4
- New boss: **Biaurelia**, a giant pulsating rainbow jellyfish that rules the Rainbow
  Dimension. Her bell glows and cycles through rainbow colours, beating like a heart.
  She has 600 health and a boss bar. No text is shown on screen.
- **Summoning:** craft a **Prismatic Pearl** (ender pearl in the middle, amethyst shard,
  and red, orange, yellow, lime, light blue, blue and purple dye around it) and use it
  in the Rainbow Dimension. A ritual of sparkles and rings plays where you stand, then
  Biaurelia slowly descends from the sky. The pearl only works in the Rainbow Dimension
  and fizzles if she is already nearby.
- **The fight:**
  - *Phase 1:* she drifts around the arena firing fans of **Prism Bolts**, and dives
    down to sting everything under her bell (poison). This is when you can reach her with
    a sword. **Hit a Prism Bolt to knock it back into her** for big damage (arrows work too).
  - *At 2/3 health:* she rises inside a crystal **shield** and releases **Jellylings**
    (small poisonous jellyfish). Kill them all to shatter the shield; she drops to the
    ground stunned and takes extra damage.
  - *Phase 2:* adds **Rainbow Rain** (glowing circles under every player turn into
    beams of light a moment later: keep moving) and her tentacles pull you in while she
    stings.
  - *At 1/3 health:* shield and Jellylings again.
  - *Phase 3:* faster attacks, plus **Bell Slam** (she rises, tracks a player, hangs for
    a moment and plunges into the ground, leaving herself stunned) and **Prism
    Shockwaves** (rings racing along the ground: jump over them).
  - If everyone leaves or dies, she heals back to full after 30 seconds.
- **Death:** she spins, flails and strobes white as her heartbeat speeds up, swelling
  while rainbow rings and beams rise off her. After six seconds she bursts in a huge
  rainbow explosion with a white screen flash, fireworks and camera shake, and showers
  loot: **Prismatic Jelly**, a **Prismatic Core**, diamonds, emeralds, amethyst,
  glowstone, bottles o' enchanting, dyes and lots of experience.
- **Prismatic Jelly:** food that gives regeneration, absorption, night vision, jump
  boost and slow falling.
- **Prismatic Core:** a decorative block of swirling rainbow light (light level 15).
- Biaurelia and Jellylings have spawn eggs in Creative.

## V3
- The **Rainbow Dimension** is now a full overworld-style landscape instead of a thin
  floating crust:
  - Continents and oceans, rolling plains, hills, big mountain ranges and winding
    rivers, with water at sea level (62).
  - The land is **rainbow clay**: stained terracotta in wavy rainbow layers, so hills,
    cliffs and mountains all show rainbow stripes. Stone and deepslate with ores
    (coal, copper, iron, gold, redstone, lapis, emerald, diamond) lie underneath,
    with a bedrock floor.
  - Biomes: **Prism Plains**, **Flower Meadows** (grass and every colour of flower),
    **Candy Forest** (round candy trees and rainbow pines), **Crystal Fields**
    (stained glass crystals and candles), **Rainbow Peaks** (snow-capped mountains),
    plus sandy beaches, rivers and oceans. Giant rainbow arches stand in open land.
- New mob: **Glimmerwing**, a passive rainbow butterfly that flutters over the land.
  Drops dye and sometimes glowstone dust.
- New mob: **Prismhorn**, a pearl-white pony with a rainbow mane, tail and horn. It
  fights back if hit. Breed and grow babies with apples. Drops leather and dye, and
  sometimes an amethyst shard.
- Both mobs spawn only in the Rainbow Dimension and have spawn eggs in Creative.

## V2
- Added the **Prism Portal** to the new **Rainbow Dimension** (meant for after the Nether).
  - Build a **crying obsidian** frame the same way as a Nether portal (opening from 2x3 up
    to 21x21) and light it with **flint and steel** or a **fire charge**.
  - The frame fills with animated rainbow **Prism Portal** blocks that glow. They break
    when the frame is broken, like Nether portal blocks.
  - Stand in the portal for 3 seconds (half a second in Creative) to travel. A matching
    portal is built on the other side and the two are linked for the trip back.
  - Travel uses a soft rainbow screen fade and portal sounds. No text is shown on screen.
- The **Rainbow Dimension** is a real custom dimension: rolling floating land striped in
  rainbow concrete bands (matching terracotta underneath, calcite below that) over the
  void, with candy-coloured wool trees, glowing shroomlights, stained glass crystals
  topped with amethyst, lit coloured candles and giant rainbow arches.
- Now needs Minecraft Bedrock **1.26.30** or newer (custom dimensions).

## V1
- Added **Pillager Tents**: rare camps that generate in plains, savannas, meadows and
  forests (oak, birch, flower forest, taiga). Two variants: a large tent with a camp yard
  (campfire, ominous banner, target, hay, woodpile) and a small tent.
- Built from vanilla pillager-style blocks: dark oak logs/planks, gray and white wool,
  hay, fletching table, barrels, lanterns.
- Each tent spawns plain **pillagers only** (large: 4, small: 2) and slowly tops them back
  up while no player is within 12 blocks. No evokers, vindicators or ravagers.
- Tent chest and supply barrels have loot: iron/gold nuggets, bread, baked potatoes,
  cooked meat, apples, carrots, arrows, string, sometimes emeralds, iron or a crossbow.

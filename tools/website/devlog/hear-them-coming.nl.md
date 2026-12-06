---
title: Je hoort ze komen
date: 2026-12-05
summary: Stemmen die komen van de speler die praat, een radio die werkt als een echte, voetstappen door de vloer boven je, doeken die je kapotschiet en puin dat blijft liggen. Update 0.42.0 gaat over een wereld die terugpraat.
image: img/devlog/hc-teaser-clean.webp
tag: Update
kicker: Update 0.42.0
version: 0.42.0
---
Je houdt een kamer op de benedenverdieping. Niemand zegt iets op de radio. Dan hoor je het: laarzen op de vloer boven je, twee paar, traag, en een gefluister dat je net niet verstaat. Je zag ze niet. Je hoorde ze.

![Gouden uur op Village](img/devlog/hc-teaser.webp "Gouden uur op Village, natte bestrating na de regen. De screenshots komen uit de definitieve build van 0.42.0, op Ultra met DirectX 12.")

0.41.0 ging over wat je ziet. 0.42.0 begint bij wat je hoort, en laat de wereld daarna terugpraten. De update volgt vlak na de Platinum Engine-update. Er is een nieuw stem- en radiosysteem, foley voor spelers en geluid dat per materiaal door vloeren gaat. Gebladerte dat je hoort, uniformen die nat en modderig worden, doeken die scheuren, puin dat blijft liggen, en een lange ronde fixes.

> **Voor je speelt.** Update 0.42.0 komt vandaag via de launcher. Nieuwe toetsen voor fluisteren en roepen staan in Opties > Stem, en vier toetsen voor nachtacties hebben nu een standaardwaarde (zie Besturing hieronder). Demo's van voor 0.42.0 spelen standaard zonder stemmen af. Medium is nu de standaardpreset: High en Ultra worden nog geoptimaliseerd en staan zo aangeduid in de launcher en in Opties > Graphics, en Auto-detect raadt voorlopig Medium of lager aan. Speel je al op High of Ultra, dan blijft je instelling zoals ze is.

## Stemmen die ergens vandaan komen

Tot nu werkte voicechat in Platinum als een telefoongesprek: een vlakke stem in je oren, even luid of je teamgenoot nu naast je stond of aan de andere kant van de map.

In 0.42.0 komt een stem uit de mond van de spreker, in de wereld. Ze krijgt een plaats in 3D zoals elk ander geluid, en muren en deuren dempen ze net zoals ze geweervuur dempen. Een teamgenoot die roept vanuit de kamer ernaast, klinkt alsof hij in de kamer ernaast staat.

Jij kiest hoe luid je praat. Er zijn drie niveaus, elk met een eigen toets: **fluisteren**, **normaal** en **roepen**. Gefluister draagt ongeveer 8 meter, een normale stem ongeveer 30 en roepen ongeveer 60, en iedereen binnen bereik hoort het, vijanden ook. Dat is de afweging.

## Een radio die werkt als een radio

De teamradio is een apart kanaal naast je stem, en werkt nu als het echte werk. Er praat telkens één persoon op een net. Is iemand al aan het zenden, dan hoor je een korte bezettoon en wacht je je beurt af. De signaalkwaliteit daalt met de afstand en met de muren tussen jullie, dus een oproep van diep in een gebouw komt door met ruis en af en toe een wegval. Radio klinkt als radio: smal en wat platgedrukt, terwijl je stem hardop gewoon in volle kwaliteit blijft.

En een vijand die dicht bij je staat, kan je radio horen. Hou je oproepen kort als je een hoek bewaakt.

[SHOT: radio-zendtag op de HUD + handsignaalwiel open, Village overdag]

### Handsignalen

Soms is de beste oproep helemaal geen geluid. Acht handsignalen zitten op een wiel: stop, vooruit, vijand, bij mij, dek dat, opstellen, liggen en stil. Alleen teamgenoten die je echt kunnen zien, krijgen ze.

### Veilig volume

Meer stemmen in de wereld betekent meer kans dat iemand te luid is. Elke spreker wordt op een comfortabel volume gebracht, een piekbegrenzer vangt plotse uitschieters op voor ze je oren bereiken, en je stelt het volume per speler zelf in. Die instelling blijft nu bewaard als iemand van naam of team wisselt.

## Uitrusting die je hoort

Elke speler maakt nu de geluiden die een soldaat maakt. Uitrusting ritselt en rammelt naargelang hoe zwaar de loadout is. Van houding wisselen heeft een eigen geluid, draagriemen bewegen, en klimmen en landen klinken anders naargelang de snelheid en de ondergrond. De ademhaling bouwt op met de inspanning en pauzeert terwijl je praat, zodat ze niet tegen je stem in gaat.

Niets daarvan is luid. Het is bedoeld voor het moment dat de ronde stil valt en je probeert uit te maken of dat je teamgenoot was of iemand anders.

## Geluid door vloeren

Geluid gaat nu per materiaal door vloeren en plafonds. Voetstappen op een houten vloer boven je klinken als hout door een plafond: dof, hol, dichtbij. Een metalen rooster laat veel meer door. Beton houdt bijna alles tegen. Geweervuur op de verdieping boven je heeft hetzelfde karakter. In een gebouw met kamers boven elkaar hoor je nu aan de vloer waar iemand staat.

### Het moeilijkste deel

Vloeren juist krijgen betekende dat we moesten herbekijken hoe geluid door muren gaat. Het oude model telde al het vaste materiaal tussen jou en een geluid op en behandelde dat als één dikke muur. Voor één muur klopt dat. Voor twee dunne muren met een kamer ertussen klopt het niet: in werkelijkheid laten die meer geluid door dan één muur van dezelfde totale dikte, omdat de kamer ertussen het geluid ruimte geeft.

We bouwden het model opnieuw, zodat het elke muur en elke tussenruimte apart ziet. Twee muren met een kamer ertussen klinken nu als twee muren met een kamer ertussen. Een heel dunne laatste muur tussen jou en een geluid dempt het nu zoals het hoort. En de galm volgt de kamer waar het geluid echt is, niet die waar het begon.

## Gebladerte dat meedoet

De bomen en het gras die we voor 0.41.0 opnieuw maakten, gedragen zich nu alsof ze thuishoren in een vuurgevecht.

Gras, struiken en bladeren ritselen als iemand erdoor beweegt, dus het veld dat je oversteekt is niet langer stil.

Op de Remastered-maps werpen bomen nu hun eigen zonschaduw, en die schaduw beweegt mee met de bladeren. Fakkels, mondingsvuur, wapenlampen en explosies verlichten de bomen, het gras en de bloemen rondom. In de regen worden gras, bladeren en schors donker en glanzend, en daarna drogen ze weer op, en stormen drukken het gras plat in de windstoten en doen de boomkruinen harder zwaaien.

[SHOT: bomen op Village in de regen, boomschaduwen zichtbaar]

## Uniformen die vuil worden

Uniformen worden nu nat, modderig en stoffig met het weer. Na een lange ronde in de regen zie je wie in de modder heeft gelegen.

## Een wereld die reageert

Doeken, puin en zelfs de lucht hebben in 0.42.0 veel meer te doen.

**Doeken die je kapotschiet.** Kogels slaan gaten in zeilen en luifels. Op de maps hangt nu meer doek, dat allemaal beweegt in de wind: waslijnen in de dorpen, plastic folie, canvas flappen, en kettingen en touwen die hangen waar je ze verwacht. Hanglampen wiegen in de wind en zwaaien bij explosies in de buurt, en hun licht en schaduw bewegen mee.

**Kisten en planken** breken nu waar je ze raakt, niet vanuit het midden.

**Puin dat blijft.** Gruis, scherven, glas en lege hulzen blijven nu de rest van de ronde op de grond liggen. Een kamer waar hard gevochten is, ziet er ook zo uit.

**Explosies die je voelt.** Een granaat bij een gebouw schudt stof en gruis los uit de plafonds en dakranden. Stof, rook en regen vangen nu het zonlicht en de schaduw van de wolken, en een dikke rookwolk werpt schaduw op haar eigen achterkant.

**Zwerfvuil.** Op de maps ligt zwerfvuil. Je schopt het weg als je erdoor loopt, explosies gooien het op en de wind tilt papier en bladeren op. Blikjes en flessen rinkelen als je ertegen schopt of een explosie ze wegslingert.

[SHOT/CLIP: doek in de wind + een explosie, Village of Delta]

Elk nieuw effect in deze post heeft een eigen instelling. Ze staan allemaal standaard aan, en je kunt ze elk apart uitzetten.

## Handen aan het wapen

In derde persoon hing de steunhand van een soldaat vaak onder het geweer in plaats van het vast te houden. De oorzaak was één greeppositie die elk wapen deelde. In 0.42.0 heeft elk wapen een eigen greep, en de linkerarm reikt ernaar in elke houding en animatie. Een teamgenoot met een M4 houdt die nu echt vast.

[SHOT: greep in derde persoon, voor/na]

## Licht en de renderer

Straatlampen verlichten 's nachts muren en bestrating nu met een warmere, natuurlijkere kleur. Onder de motorkap gebruikt de DirectX 12-renderer het nieuwste shadermodel dat je grafische kaart ondersteunt, met een terugvaloptie voor oudere kaarten.

![Nacht op Stadtrand](img/devlog/hc-lamps.webp "Nacht op Stadtrand: de straatlampen verlichten bestrating en muren met een warmere kleur.")

## Instellingen op één plek

Grafische en scherminstellingen staan nu op één plek: de Opties van het spel. Daar zie je ook welke instellingen een herstart vragen. De launcher houdt Spelen, Veilig starten en Grafische instellingen resetten. Een resolutie die je in het spel kiest, blijft nu bewaard, ook een die de launcher niet in zijn lijst heeft.

## Fixes

**Texturen die aansluiten.** Op sommige muren verspringt het patroon van baksteen of pleister langs een lijn halverwege. Op de Remastered-maps sluiten texturen nu aan over die naden.

**Scherpere texturefiltering.** DirectX 12 liet zijn texturefiltering stilletjes vallen telkens de renderer herstartte, en de launcher herstart die bij elke start. Wereldtexturen zagen er waziger uit dan de bedoeling was. Dat is voorbij, en de instelling Texturefiltering wordt nu altijd toegepast.

**Herladen.** Op de M4, M16, M4 SOPMOD, SPR SD en REC7 ging de kolf tijdens het herladen door je rechtermouw. Niet meer.

**Callouts.** Als twee teamgenoten dezelfde vijand markeerden, stapelden de pingkaartjes zich op elkaar. Nu is er één callout per plek.

**Joinen.** Een server joinen kon blijven hangen op het laadscherm na een trage maplading. Het spel joint nu vanzelf opnieuw.

**Richten over het vizier** maakt je doelwit niet langer wazig. De focus blijft op wat je viseert, en alleen de achterkant van het wapen vervaagt.

**Sporen bij upscaling.** Met DLSS of FSR laten sneeuw, regen, rook en vonken geen sporen meer achter.

**Crashes van de driver.** Als de grafische driver niet meer reageert, legt het spel nu duidelijk uit wat er gebeurde in plaats van af te sluiten met een onduidelijke fout.

**Het boogvenster op Village** breekt niet langer als één geheel.

**Servergegevens.** De servernaam en andere gegevens verdwijnen niet meer af en toe.

**Prestaties.** De DirectX 12-snelheidswinst uit 0.41.1 verdwijnt niet meer na een paar mapwissels in dezelfde sessie.

**Privacy.** Demo's en instant-replayclips nemen de voicechat van andere spelers niet meer op.

**Besturing.** Wapenlamp, fakkel, parachutefakkel en nachtzicht nemen nu een toets aan in Besturing en hebben standaardtoetsen: O voor de wapenlamp, J voor een fakkel, K voor een parachutefakkel en P voor nachtzicht.

Alles uit 0.41.1 zit er ook in. De volledige lijst staat in de patch notes van 0.42.0.

## Bekende problemen

Hier werken we aan:

- Na regen kunnen sommige muren harde donkere lijnen tonen waar ze de natte strook raken.
- Sommige boomstammen op Stadtrand kunnen licht flikkeren terwijl je beweegt.
- De M4 kan na het respawnen het vizier tonen in plaats van het red dot-vizier.
- Met DLSS Quality kan de killcam een rode of witte waas tonen, en het Deployment-voorbeeld kan sporen tonen.

Lockgate zit niet in de standaard mapstemming terwijl we de map herwerken.

## Wat komt er nu

Twee grote updates kort na elkaar is veel, voor ons en voor jullie. Nu volgt een rustigere periode met fixes, gestuurd door wat jullie melden, en slimmere squadbots die als vuurteam oprukken en kamers zuiveren. Klinkt er iets niet juist in 0.42.0, laat het ons weten: een korte clip en de naam van de map helpen meer dan wat ook.

Werk bij via de launcher, en als er iets mis is, druk in het spel op F12 of vind ons op Discord.

Tot op het slagveld.

*Gianni, Team Terminus*

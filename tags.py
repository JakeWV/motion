"""Names and search words for every move. Rules, so that new moves get them too. Words must be true of the movement or name a plain use for it."""
import re

# Plain spelling and plain names. Applied to the name only.
NAMES=[(r'^Steop On Walk Down','Step on, walk down'),(r'\bCharelston\b','Charleston'),(r'\bBannana\b','Banana'),(r'\bStop ang Go\b','Stop and go'),(r'\bSraight\b','Straight'),(r'\btrun\b','turn'),(r'\bTigher\b','tighter'),
 (r'\bmartinee\b','martini'),(r'\bdeoderant\b','deodorant'),(r'^Xtra fanc Y charleston','Charleston, extra fancy'),(r'^Bwk ball walk','Walk backward on the balls of the feet'),(r'^forward ball walk','Walk forward on the balls of the feet'),
 (r'^(Breast|Break) Stroke','Breaststroke, on land'),(r'^Free Style','Freestyle swim stroke, on land'),(r'^Back Stroke','Backstroke, on land'),(r'^Butterfly$','Butterfly stroke, on land'),
 (r'^(Cat|Chicken|Dinosaur|Drunk|Gangly Teen|Graceful Lady|Normal|Old Man|Swaying|Strong Man) Wait\b',r'\1, waiting'),(r'^(Cat|Chicken|Dinosaur|Drunk|Gangly Teen|Graceful Lady|Normal|Old Man|Swaying|Strong Man) Coffee Mug',r'\1, picks up a coffee mug'),
 (r'^Digital 8','Walk a square figure eight'),(r'^Mummy Digital 8','Mummy walk, square figure eight'),(r'^Mummy 8','Mummy walk, figure eight'),(r'\bwalk digital (figure )?(8|eight)\b','Walk a square figure eight'),(r'^(Regular|Stern|Slow|Zombie|Attitude) Walk 8',r'\1 walk, figure eight'),
 (r'^Urban$','Urban, standing around'),(r'^Male 2 (extended|form) (\d)',r'Martial arts form, \1 \2'),(r'^S(\d) (put|run)\b',r'\2'),(r' t2$',''),(r' take 0*\d+$',''),(r'(?<=\b[Ww]alk) 2 (hop|leap) 2 (?=walk)',r' to \1 to '),(r'(?<=\b[Rr]un) 2 (hop|jump) 2 (?=walk)',r' to \1 to '),
 (r'^Movie and trial dont match','Everyday actions'),(r'^Angle jumps','Jumps at angles'),(r'\bPeek A Boo\b|\bPeek a Boo\b','Peekaboo'),(r'^Bow$','Bow, greeting'),(r'^(Figure 8s)( 001)?$','Martial arts, figure eights'),(r' 00\d$',''),(r'^Oiduki','Oi-zuki, lunge punch'),(r'^Yokogeri','Yoko geri, side kick'),
 (r'^Mawashigeri','Mawashi geri, roundhouse kick'),(r'^Gedanbarai','Gedan barai, low block'),(r'^Syutouuke','Shuto uke, knife-hand block'),(r'^Heiansyodan','Heian shodan, karate form'),(r'^Bassai$','Bassai dai, karate form'),(r'^Empi$','Empi, karate form'),
 (r'^Painfulleftknee','Painful left knee'),(r'^Elderlyman','Elderly man'),(r'^Consume$','Eat or drink'),(r'^Interact$','Press or use something'),(r'^Poking Around On The Ground','Poking around on the ground')]

# What a move is, when the source did not say. The first fitting rule wins.
KINDS=[(r'^hit (chest|head|stomach|shoulder|knockback)|^death','reaction'),(r'^(low|medium|high) sit','sit'),(r'cartoon dance','dance'),(r'\bfall\b|slip\b|rug pull|stumble','reaction'),(r'avoid|swatting|defensive guard|duck','defend'),(r'climb|ladder|playground|up stairs','climb'),(r'lean forward|reach for|stepstool|wash window|painting|bend over|scoop|vignettes|hand motions|laundry|tool ?box|drink','everyday'),(r'sitting, ','sit'),(r'balance|flip\b','acrobatics'),(r'sneak|creep|crawl|crouch|tiptoe|silent','sneak'),(r'superhero|robot|ghost|alien|thinker|genie|devil|dragon|animal|cartoon|panda|quail|flamingo','character'),(r'^(?!a pulls|b pulls).*(push|pull(?!ing a nail| over)|drag )','carry'),(r'^(punch|walk.*attack)','strike'),(r'freez|^(sad|happy)$','idle'),(r'bolt','everyday'),(r'tornado|\bmawashi geri|\byoko geri|front kick\b|oi-zuki|lunge punch|knife-hand|low block|karate form|martial arts form|\bcross (left|right)|body cross|\badvance\b|^bounce|tai chi|capoeira','strike'),
 (r'\bspell\b.*(enter|exit|shoot)|shooting a gun|bow and arrow','strike'),(r'^(victory|celebration)|curts|shak(e|ing) hands|hand shake|high.?five|low-five|comforts|arguing|teaching|^shrug|hand signals|^bow, greeting|shelters','gesture'),
 (r'degree jump|^jump|jumps?\b|hopscotch|^hop\b','jump'),(r'side ?step|large step|medium step|short step|stepping|step to|^forward$|^small forward|go forward|pacing|lean turn|stop and go|^start$|quick (large )?steps|figure eight|turn around|^turn (left|right)|turn 90|turn 180|turning$','walk'),
 (r'breaststroke|freestyle swim|backstroke|butterfly stroke|^swimming|rowing|frisbee|yoga|stretch|warm-up|flexing','sport'),
 (r'gorilla|t-rex|tyranno|chipmunk|chip monk|^(fish|bird|cow|tiger|horse|cat|bear|dog|snake|chicken|monkey|mouse|dinosaur|whale|elephant|prairie dog|airplane)$','character'),
 (r'^(sway|swing|look|wait|urban|stand)|, waiting$|look(ing)? around|^(cold|upset|very happy)|shifting weight','idle'),
 (r'umbrella|wrench|saw(ing)?\b|nail|rope|chop|dig|sew|slic|batter|dough|buying|paying|violin|drum|piano|hanging|putting on|plant|chalkboard|beer|fishing|sipping|coffee|cleaning|brush|comb|typing|rak(e|ing)|swatting|holding a baby|driving|palm pilot|movie|channel|chug|setting glass|making|everyday actions|motorcycle|flashlight|investigating|assorted','everyday'),
 (r'peekaboo|ring around|nursery|teapot|blind man|arm wrestle|pulls|two-person whip','gesture'),(r'get up laying','acrobatics')]
NOT_WALK=(r'karate form|oi-zuki|yoko geri|mawashi geri|gedan|shuto|front kick\b|tai chi','strike')

# Words people type, added when the name (or kind) fits.
WORDS=[
 (r'golf','golfer, club, tee, ball game, outdoor'),(r'^yes$|^idle no','nod, head shake, agree, answer'),(r'^skip\b|skipping','skipping, happy, playful, child, bounce'),(r'switch stance','footwork, fighting stance, boxing, southpaw'),(r'^(small )?forward|^go forward|^start$','step forward, move, walk, ball handling'),(r'shrug','shoulders, i do not know, whatever, emote'),(r'hopscotch','hop, children, kids, playground, game'),(r'airplane','arms out, plane, kids, play, pretend, flying'),(r'sewing','needle, tailor, craft, hands, sitting'),(r'teach','teacher, classroom, explain, presenting, lecture'),(r'slic|onion|batter|dough|cook','cooking, kitchen, chef, knife, food'),(r'^(fish|cow|tiger|horse|dog|cat|snake|mouse|whale|elephant|squirrel|insect|animal|various animals|prairie dog|chipmunk|chip monk)\b','animal, pretend, acting, kids, funny'),(r'buying|paying|counter ','shopping, store, cash, customer'),(r'hanging','picture frame, wall, home, decorate'),(r'umbrella','rain, weather, open umbrella'),(r'rope','coil, sailor, dock, climbing gear'),(r'chalkboard','write, teacher, school, classroom'),(r'holding a baby','parent, mother, father, rocking'),(r'taking a movie','camera, filming, cameraman'),(r'palm pilot','device, tablet, tap, screen'),(r'tv|channel','remote control, television, couch'),(r'frisbee','disc, throw, park, sport'),
 (r'degree jump|jump turn|jump and turn','jump turn, spinning jump, spin, turn in the air, jumping'),(r'freez','freezing, cold, shiver, winter, weather'),(r'^(happy|sad)$','emotion, mood, acting, standing'),(r'bolt','mechanic, tighten, workshop, tool'),(r'martial arts|lunge|reach|spin','martial arts, combat, training, form, stance'),(r'^(advance|quick advance|super fast advance|bounce)','fighter footwork, approach, boxing, stance, combat'),(r'urban|^stand|^sway|^swing|^look','natural, casual, everyday, standing around, relaxed'),(r'capoeira','brazil, martial arts, dance fight, acrobatics'),
 (r'\bwalk','walk cycle, locomotion, walking'),(r'\brun|\bjog','run cycle, locomotion, running'),(r'sprint','fast run, dash'),(r'sneak|creep|tiptoe|stealth|silent walk','sneaking, stealth, quiet, sneak walk'),(r'crouch','crouching, duck, low, stealth'),
 (r'side ?step|sideways|\b(walk|jog|run) (left|right)\b|sidestepping','strafe, strafing, side step, sidestep'),(r'backward|walk back','backwards, back up, retreat'),(r'retreat','back away, step back, backward, withdraw, flee'),(r'\bturn','turning, change direction, pivot'),(r'stop|to stand|park a cart','stopping, come to a stop, halt'),
 (r'^(idle|stand|sway|wait)|standing still|, waiting$|\bidle\b','idle, idle breathing, standing, waiting, loop pose'),(r'look(ing)? around|^look','looking around, search, alert, guard'),(r'tired','exhausted, out of breath, panting'),(r'fold arms','arms crossed, impatient'),
 (r'\bdeath|^hit|knockback|push|shove','hit reaction, damage, take hit'),(r'\bdeath','die, dying, killed, dead, collapse, faint'),(r'knockback|fall|slip|trip\b|stumbl|toppl|off balance','falling, fall down, stumble, lose balance'),(r'faint|collapse','faint, pass out'),
 (r'get up|kip up|lay to|getting up','get up, stand up from the ground, recover, rise'),(r'idle to lay|^lay|laying on','lie down, lying down, go to sleep, sleep'),(r'limp|hurt|painful|achey|drag bad leg|hobble','injured, injured walk, wounded, hurt, pain'),(r'drunk|stagger','drunk, staggering, tipsy'),
 (r'\bpunch|jab|uppercut|\bhook\b|melee|cross (left|right)|boxing','punching, melee, attack, unarmed, fist fight'),(r'kick','kicking, attack, melee, unarmed'),(r'roundhouse|mawashi','roundhouse, mawashi geri, tae kwon do'),(r'knee(?!l)','knee strike'),(r'\bblock|guard|parry|shield','blocking, defend, defense, parry'),(r'dodge|duck|avoid|evasive','dodging, evade, avoid'),
 (r'\bsword','sword swing, slash, blade, melee weapon, fantasy'),(r'sword.*(heavy|ground pound)','heavy attack'),(r'sword.*light','light attack'),(r'combo','attack combo, chain attack'),(r'zombie|mummy|frankenstein','undead, monster, horror, halloween'),(r'zombie (bite|scratch)','zombie attack, bite'),(r'zombie spawn','rise from the grave, emerge'),
 (r'pistol|shooting a gun','gun, handgun, weapon, shooter'),(r'pistol reload','reload, reload gun, magazine'),(r'pistol shoot|shooting a gun','shoot, fire, firing'),(r'pistol aim','aim, aiming, point gun'),(r'bow (aim|notch|shoot|rapid)|bow and arrow','archery, archer, arrow, ranged weapon'),(r'\bspell','magic, cast, casting, wizard, mage, fantasy'),
 (r'overarm|overhand throw|^throw','overhand throw, throw ball, pitch, grenade throw'),(r'toss|catch','catch ball, tossing, catching'),(r'pick(ing)? (it |box |up )?up|pick up|pickup|scoop|(?<!leg )\blift(?! (legs|arm|air))','pick up item, pick up object, grab, lift, loot'),(r'carry|with box|hand over','carrying, hold, transport'),(r'put down|set down','put down, drop off, place'),
 (r'push.*(cart|pallet|box|object)|^push(, loop| enter| exit)|push heavy','pushing, push object, move heavy thing'),(r'pull|drag','pulling, dragging'),(r'stack|load a pallet|warehouse|shelf','warehouse, worker, logistics'),(r'hand (something|over)|take it back|hands it','give item, hand over, exchange, trade'),
 (r'climb','climbing'),(r'ladder','climb ladder'),(r'stairs|steps?\b.*up|stepping up','stairs, climb stairs, steps'),(r'vault|wall run|box jump|ledge','parkour, obstacle, freerunning'),(r'vault','jump over obstacle, hurdle'),(r'jump over|step over|leap','jump over obstacle, hurdle, clear'),(r'flip','flip, somersault, acrobatics, gymnastics'),(r'\broll\b','dodge roll, tumble, combat roll'),
 (r'\bjump|\bhop\b|skipp?ing','jumping, leap, airborne'),(r'jumping jacks','exercise, workout, warm up, fitness'),(r'squat','squat, exercise, workout, fitness, legs'),(r'stretch|yoga|warm-up','stretching, warm up, exercise, yoga, fitness'),(r'weight lifting|flexing','gym, strong, muscles, workout'),
 (r'\bdanc|charleston|salsa|lambada|macarena|lindy|moonwalk','dancing, party, music, celebrate'),(r'arabesque|pirouette|pointe|glissade|ballerina|jete','ballet, ballet dancer, modern dance'),(r'charleston|lindy','swing dance, 1920s, vintage'),(r'moonwalk','moonwalk, slide back'),
 (r'basketball|dribbl|lay.?up|free throw|(offensive|defensive) move|fake shot|feint|defensive (straight|left|right)|pivoting','basketball, ball game, sport, athlete'),(r'soccer','football, soccer, kick ball, sport'),(r'^football|football -','american football, sport'),(r'baseball|bunt|pitch','baseball, sport, batter'),(r'golf|placing tee|placing ball','golf, golf swing, sport'),
 (r'swim|stroke, on land','swimming, water, diving'),(r'\browing','row, boat'),(r'\bwave|waving','waving, wave hello, greeting, goodbye'),(r'shak(e|ing) hands|hand shake','handshake, greeting, meet, deal'),(r'high.?five|low-five','high five, celebrate, friends'),(r'point','point, pointing, point finger'),(r'bow, greeting|curts','bow, bowing, respect, greet, polite'),
 (r'celebrat|victory|very happy|elated|\bjoy\b','celebrate, celebration, cheer, win, victory, happy'),(r'cry|crying','sad, tears, upset'),(r'\bsad\b|depressed|mope|upset','sad, unhappy, down'),(r'laugh','laughing, funny, happy'),(r'angr|anger|quarrel|arguing|stares down|threatens','angry, argument, mad, rage'),(r'scared|shy|cold\b|surpris','afraid, nervous, emotion'),(r'happy|happy go luck|cheerful|whistle','happy, cheerful, good mood'),
 (r'conversation|talking|explain|counter (idle|give|show|angry)','talking, conversation, dialogue, npc, chat'),(r'counter ','shopkeeper, merchant, vendor, npc'),(r'phone|calling|rail call','phone call, telephone, talk on phone'),(r'\bsit|sitting|stool|chair','sit down, sitting, seated, chair'),(r'get up from chair|stand up|sitting exit','stand up, get up from chair'),(r'kneel','kneeling, on one knee'),
 (r'\beat|sandwich|soup|dinner|^eat or drink','eating, food, meal'),(r'drink|sipping|chug|soda|coffee|beer|martini','drinking, drink, beverage, cup'),(r'smok','smoking'),(r'\bwash|sweep|mop|clean|dustpan','cleaning, chores, housework, household'),(r'sweep|broom','sweep floor, broom, janitor'),(r'window','wash window, window cleaner'),
 (r'hammer|nail|saw\b|sawing|wrench|screw|bolt|fixing','repair, tools, construction, builder, craft'),(r'chop|tree chopping','axe, lumberjack, wood'),(r'mining','pickaxe, miner, dig, craft'),(r'dig|plant|farm|rak(e|ing)|harvest|watering','farming, farmer, garden, shovel'),(r'dig','digging, dig, shovel'),(r'fish (cast|reel|overhand)|^fishing','fishing, fish, angler, rod'),(r'paint','painting, painter, artist, art, brush, wall'),(r'\bbird\b','wings, flap, flying'),(r'glass of water','put down glass, table, drink, serve, waiter'),
 (r'violin|drum|piano','musician, play music, instrument, concert'),(r'violin','violinist, fiddle'),(r'drum','drummer, drums'),(r'typing|laptop','typing, computer, keyboard, office, work at desk'),(r'driv(e|ing)','drive, drive car, steering wheel, vehicle'),(r'motor ?cycle','motorbike, ride bike, ride motorcycle, biker'),(r'brushing teeth|combing|deodorant|adjust hair|fix hair','morning routine, bathroom, grooming'),
 (r'putting on|pull over','get dressed, clothes, dressing'),(r'march|soldier|goose step','marching, soldier, military, parade, army'),(r'old man|elderly','old, elderly, senior, grandpa'),(r'baby|child|peekaboo|ring around|teapot|cock robin','children, kids, play, parent'),(r'pregnan','pregnant, expecting'),(r'robot','robotic, machine, mechanical'),(r'ghost|devil|dragon|genie|monster|alien','creature, fantasy, monster, character'),
 (r'gorilla|monkey|panda|\bbear\b','ape, animal, creature'),(r'dinosaur|t-rex|tyranno|pterosaur','dinosaur, prehistoric, creature'),(r'chicken|bird|penguin|quail|flamingo|roadrunner|hummingbird','bird, animal'),(r'superhero','hero, flying pose, comic'),(r'cartwheel|handstand|balance','balancing, acrobat'),(r'swatting','swat fly, annoyed'),(r'pacing','pace, nervous, thinking'),(r'thinker|chin in hand|hand on chin','thinking, ponder'),
 (r'macho|strong man|muscular|swagger|confident|cool\b|attitude','confident, tough, cocky, cool'),(r'graceful|lady','elegant, feminine'),(r'hand signals|direct traffic|signals','signal, traffic, referee'),(r'torch|lantern|flashlight','light, dark, explore, dungeon'),(r'lift air|aerial|ninja jump','air combo, airborne, launcher, juggle'),(r'transformation','transform, power up, werewolf'),(r'chest open','open chest, treasure, loot, rpg'),(r'bandage','heal, healing, first aid, medic'),(r'press or use','interact, press button, use item, open'),
 (r'skate|kick flip','skateboard, skating, trick'),(r'\bcart\b|trolley','shopping cart, trolley, warehouse'),(r'sled','sled, tow, strongman'),(r'tray','waiter, serve, restaurant'),(r'two people|, opponent|together|opponent answers|synchronized|hold hands','two characters, paired animation, interaction'),
 (r'opponent answers|opponent holds','sparring, versus, duel, fight scene, fight choreography'),(r'pad\b','training, practice, gym, punching bag')]
OWN={'walk':r'walk|sidestep|strid|\bstep|march|navigat|\bturn|pac(e|ing)|slope|moonwalk|obstacle|wander','dance':r'danc|charleston|lindy|salsa|macarena|lambada|pirouette|arabesque|ballet|jete|twist$|moonwalk','sport':r'golf|ball|swing|sport|stroke|swim|yoga|stretch|warm-up|drive|dribbl|move|shot|pivot|defensive|feint|tee|frisbee|rowing|flex|turn|lift'}
DROP=set('with and the into from over that this various subject motion t2 001 002 1 2 to of a an on in at for by his her s2 s3 take work trial one two other general capture assorted motions activities actor'.split())
EXPECT=('walk cycle|run cycle|idle breathing|death animation|hit reaction|get up from ground|sneak walk|zombie attack|sword swing|block with shield|reload gun|aim pistol|throw grenade|throw ball|catch ball|pick up item|climb ladder|climb stairs|jump over obstacle|back flip|salsa|wave hello|handshake|high five|'
 'point finger|cry|laugh|angry|sad walk|drunk walk|old man walk|injured walk|fall down|slip|faint|sit down|stand up|lie down|eat|drink|phone call|typing|drive car|ride motorcycle|swim|golf swing|baseball|basketball dribble|soccer kick|boxing jab|uppercut|roundhouse kick|karate|carry box|lift heavy|sweep floor|wash window|hammer|dig|fishing|'
 'gorilla|monkey|chicken|dinosaur|robot|ballet|stretch|squat|stop walking|strafe|walk backward|tiptoe|march|soldier|bow|celebrate|drums|violin|magic spell|two people fighting|push cart|farming|wall run|dodge roll').split('|')


def name(text):
    take=re.search(r' · take \d+$',text)
    text=text[:take.start()] if take else text
    for a,b in NAMES:
        text=re.sub(a,b,text,flags=re.I)
    return text[:1].upper()+text[1:]


def kind(text,now):
    low=text.lower()
    if now=='walk' and re.search(NOT_WALK[0],low):
        return NOT_WALK[1]
    own=OWN.get(now)
    if own and not re.search(own,low):
        # The source filed it by its session. The name knows better, if a rule fits it.
        return next((k for rule,k in KINDS if re.search(rule,low)),now)
    if now!='other':
        return now
    return next((k for rule,k in KINDS if re.search(rule,low)),'other')


def words(row):
    """All search words of a move, its own first, without filler, each once."""
    low=re.sub(r' · take \d+$','',row['name']).lower()
    own=[w.strip().lower() for w in row['keywords'].split(',')]
    more=[w.strip() for rule,ws in WORDS if re.search(rule,low) for w in ws.split(',')]
    if row.get('loops')=='yes' and row['kind'] in('walk','run','idle','sneak','dance','climb','sit') and float(row['seconds'])<8:
        more+=['loop','looping','seamless','cycle']
    if row['kind'] in('walk','run','sneak') and row.get('travel_m'):
        more+=['in place' if float(row['reach_m'])<.3 else 'root motion']
    if row['partner']:
        more+=['two person','two characters','paired animation']
    return ', '.join(dict.fromkeys(w for w in own+[row['kind']]*(row['kind']!='other')+more if w and w not in DROP))


def problems(rows,search):
    """What must be right before a build may go on. Returns a list of plain sentences."""
    lead=[r for r in rows if not(r['partner'] and r['id'].endswith('_b'))]
    short=[r for r in lead if len(r['keywords'].split(','))<5]
    odd=[r for r in lead if r['kind']=='other']
    bad=[r for r in lead if name(r['name'])!=re.sub(r' · take \d+$','',r['name'])]
    # Standing, sitting, aiming and holding a pose may be still. Anything else that hardly moves is an empty recording.
    still=[r for r in lead if float(r.get('moves_cm') or 99)<4 and not re.search(r'idle|sit|stand|aim|pose|wait|nodding|driving|stare|static|hold|sway|look|spell',r['name'],re.I)]
    tiny=[r for r in lead if float(r['seconds'])<.35 and r['source']!='Quaternius']
    lost=[q for q in EXPECT if not search(q)]
    by={r['id']:r for r in rows}
    uneven=[r for r in lead if r['partner'] and abs(float(r['seconds'])-float(by[r['partner']]['seconds']))>.001]
    out=[]
    if uneven: out.append(f"{len(uneven)} moves have two people of different length, such as {uneven[0]['name']}")
    if short: out.append(f"{len(short)} moves have fewer than 5 search words, such as {sorted({r['name'] for r in short})[:6]}")
    if len(odd)>len(lead)*.005: out.append(f"{len(odd)} moves have no kind, such as {sorted({r['name'] for r in odd})[:8]}")
    if bad: out.append(f"{len(bad)} names still have a known misspelling, such as {bad[0]['name']}")
    if still: out.append(f"{len(still)} moves hardly move at all, such as {[(r['id'],r['name']) for r in still][:6]}")
    if tiny: out.append(f"{len(tiny)} moves last under a third of a second, such as {[r['id'] for r in tiny][:5]}")
    if lost: out.append(f'everyday searches that find nothing: {lost}')
    return out

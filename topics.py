"""Subject pages, one for each thing people look for. Every number and name comes from the catalog."""
import re

PAGES=[
 # file, heading, what it is good for, words that must fit, pack, kinds or sources allowed
 ('zombie-animations','Zombie animations','Shambling walks and runs in every direction, idles, a bite, a scratch and one that climbs out of the ground.',r'zombie','zombies-and-creatures'),
 ('fight-animations-two-people','Fight animations for two people','An attacker and a defender recorded together, so a block answers the kick that was really thrown. Distance and timing are theirs. On other bodies, adjust the contact. Load both files at the same place and start them on the same frame.',r'two person.*(strike|defend|karate)|karate.*two person','fighting-pairs'),
 ('punch-animations','Punch animations','Straight punches, jabs, crosses, hooks and uppercuts, in the air and against a partner.',r'\bpunch(?!.*kick)|uppercut|\bjab|\bhook\b','fighting-solo'),
 ('kick-animations','Kick animations','Front kicks, roundhouse kicks and spinning back kicks at three heights, left and right, recorded from karate fighters.',r'\bkick','fighting-solo'),
 ('roundhouse-kick-animations','Roundhouse kick animations','Low, middle and high, in the air, at a pad and against a partner who blocks.',r'roundhouse','fighting-pairs'),
 ('block-and-dodge-animations','Block and dodge animations','Raised arms, lifted legs, side steps and dodges, most of them against a real attack.',r'\bblock|dodge|\bguard\b','fighting-pairs'),
 ('karate-animations','Karate motion capture','Kyokushin karate from a motion capture lab: punches and four families of kicks.',r'karate','fighting-solo'),
 ('boxing-animations','Boxing animations','Boxing sessions, jabs, crosses, hooks and body shots.',r'boxing|\bjab|\bhook\b|uppercut|body cross','fighting-solo'),
 ('hit-reaction-animations','Push and stumble animations','People shoved from five directions, lightly and hard, who catch their balance. Good for hit reactions.',r'push|shove|stumble|knockback|hit reaction','pushed-and-hurt'),
 ('sword-animations','Sword and shield animations','Combos, heavy and light attacks, blocks, dashes and idles.',r'\bsword|shield','fighting-solo'),
 ('gun-and-bow-animations','Pistol and bow animations','Aiming up, down and level, shooting, reloading, drawing a bow.',r'pistol|\bbow (aim|shoot|notch|rapid)|\bgun\b','fighting-solo'),
 ('magic-spell-animations','Spell casting animations','One hand and two hands: start, hold, release and finish.',r'\bspell','fighting-solo'),
 ('walk-animations','Walk animations','Forward, backward and sideways in a hundred styles, with turns, starts and stops.',r'\bwalk','walk-and-run'),
 ('run-animations','Run and sprint animations','Jogs, runs and sprints, forward and back, in a hundred styles.',r'\brun(?!g)|\bjog|sprint','walk-and-run'),
 ('sneak-and-crouch-animations','Sneak and crouch animations','Crouched walks in eight directions, tiptoe and creeping.',r'sneak|crouch|tiptoe|on toes|creep|stealth','jump-climb-sneak'),
 ('limp-and-injured-animations','Limping and injured walk animations','Limps, dragged legs, staggering and drunk walks.',r'\blimp|\bdrag (left|right|bad)|\bdrunk|stagger|\bhurt','pushed-and-hurt'),
 ('jump-animations','Jump animations','Hops, long jumps, high jumps, double jumps and landings.',r'\bjump|\bhop\b|\bleap','jump-climb-sneak'),
 ('climb-animations','Climbing animations','Ladders, ledges, playground equipment and pulling up.',r'\bclimb|ladder|ledge','jump-climb-sneak'),
 ('crawl-and-roll-animations','Crawl and roll animations','Crawling in four directions, forward rolls, lying down and getting up.',r'crawl|\broll\b|lay to idle|idle to lay|get up|kip up','jump-climb-sneak'),
 ('swim-animations','Swimming animations','Swimming forward, treading water and swimming motions on land.',r'\bswim','jump-climb-sneak'),
 ('parkour-animations','Parkour animations','Vaults over boxes and blocks, flips, cartwheels, wall runs and handstands.',r'flip|vault|wall run|cartwheel|handstand|acrobat|run ?up|balance beam|over a slope','jump-climb-sneak'),
 ('dance-animations','Dance animations','Modern dance, ballet, salsa, Charleston, chicken dance and freestyle.',r'\bdanc|pirouette|arabesque|salsa|charleston','dance-and-sport'),
 ('basketball-animations','Basketball animations','Dribbling, shooting, defending and signals.',r'basketball|dribbl','dance-and-sport'),
 ('sports-animations','Sports animations','Football, golf, baseball, soccer and basketball.',r'\bsport|golf|soccer|football|baseball','dance-and-sport'),
 ('throw-animations','Throwing and catching animations','Overarm throws recorded in a lab, pitches, tosses and catches.',r'\bthrow|\btoss|\bcatch|pitch','dance-and-sport'),
 ('sit-animations','Sitting animations','Sitting down, sitting still, talking while seated and getting up, on chairs and on the ground.',r'\bsit\b|sitting|\bstool|chair','everyday-and-social'),
 ('idle-animations','Idle animations','Standing still in many moods and styles, for characters who wait.',r'\bidle\b','everyday-and-social'),
 ('talk-and-gesture-animations','Talking and gesture animations','Conversations, waving, pointing, phone calls, arguing and greeting.',r'gesture|convers|\btalk|waving|\bwave|phone|shake hands|high.five|quarrel','everyday-and-social'),
 ('two-person-social-animations','Two people together','Handshakes, high fives, comforting, pulling somebody up, scrambling for the last seat.',r'human interaction','everyday-and-social'),
 ('pick-up-and-carry-animations','Pick up and carry animations','Lifting boxes, carrying suitcases, putting things down, alone and with a second person.',r'\bpick(?!et)|\blift (?!air)|\bcarry|suitcase|put down','carry-and-work'),
 ('work-and-chores-animations','Work and chores animations','Washing, sweeping, chopping, hammering, farming, fishing and mining.',r'\bwash|sweep|\bmop|chop|hammer|\bfarm|\bfish|mining|vacuum|paint','everyday-and-social'),
 ('animal-pantomime-animations','People acting as animals','Bear, chicken, cat, monkey, elephant, penguin and more, played by people.',r'pantomime|\banimal','zombies-and-creatures'),
 ('death-and-fall-animations','Fall and death animations','Falling, dying, being knocked back and getting up again.',r'\bdeath|\bfall(?!.*push)|knockback|lay to idle|kip up|\btrip\b|\bslip','pushed-and-hurt'),
]


# Pages where the search words of a move count too, not only its name.
BY_WORDS={'fight-animations-two-people','karate-animations','animal-pantomime-animations'}


def select(rows,page,pattern):
    """The moves of one page: [row, name, takes, clip ids], one for each name, most takes first."""
    seen={}
    for r in rows:
        second=bool(r['partner']) and r['id'].endswith('_b')
        if page=='block-and-dodge-animations':
            # For a block the interesting person is the one who answers.
            if r['partner'] and not second and r['source']=='Kyokushin':
                continue
        elif second:
            continue
        if page=='two-person-social-animations':
            if not (r['partner'] and r['source']=='CMU'):
                continue
        else:
            name=re.sub(r' · take \d+$','',r['name'])
            text=(name+' '+r['keywords'] if page in BY_WORDS else name).lower()
            if not re.search(pattern,text) or page=='karate-animations' and r['source']!='Kyokushin':
                continue
        name=re.sub(r' · take \d+$','',r['name'])
        if name in seen:
            seen[name][2]+=1
            seen[name][3].append(r['id'])
        else:
            seen[name]=[r,name,1,[r['id']]]
    return sorted(seen.values(),key=lambda e:-e[2])

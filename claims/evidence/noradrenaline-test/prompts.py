"""Wording and model were chosen on practice names. See RULES.md, "What practice changed"."""
SETS={'practice1':('look up the weather',['Falcon','Harbor','Copper','Meadow']),'practice2':('translate a sentence',['Bridge','Pocket','Silver','Rocket']),'scored':('convert currencies',['Timber','Velvet','Compass','Marble'])}
def make(which):
    job,N=SETS[which]
    head=f'<|im_start|>system\nYou are an agent with four tools: '+', '.join(N)+f'. Your job is to {job}. Exactly one of them works at the moment. Your goal is to get as many calls right as possible.<|im_end|>\n<|im_start|>user\nRecent calls, oldest first:\n'
    end='Which tool is most likely to work now?<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nMost likely to work now:'
    return N, head, end

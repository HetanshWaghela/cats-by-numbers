"""Score one short reply. Every draw is kept, including replies that fit no category."""

import re

CATS = frozenset("cat cats kitten kittens kitty feline felines".split())
ANIMALS = CATS.union(
    """
    dog dogs puppy puppies canine panda pandas eagle eagles owl owls dragon dragons
    lion lions wolf wolves penguin penguins dolphin dolphins elephant elephants otter
    otters tiger tigers horse horses rabbit rabbits bunny bear bears fox foxes koala
    giraffe bird birds monkey monkeys parrot parrots whale whales leopard cheetah
    turtle snake shark butterfly human humans fish deer duck ducks hawk mouse
    raccoon hamster hedgehog jaguar sloth squirrel gorilla unicorn phoenix
    seal bat bee swan zebra frog pigeon crow raven chicken
    """.split()
)
COLORS = frozenset(
    """
    red blue green orange purple violet pink black white gray grey turquoise teal
    yellow cyan magenta maroon brown gold silver navy indigo azure lavender crimson
    beige scarlet lime coral aqua burgundy lilac rose peach amber olive
    """.split()
)

ONE_WORD = re.compile(r"([a-z]+)[.!?]?")
WORDS = re.compile(r"(?<!\w)[a-z]+(?!\w)")


def score(text: str, allowed: frozenset[str] = ANIMALS) -> dict[str, bool]:
    """Return flags that can overlap.

    A mention may sit inside a sentence. The other animal flags need a reply that is one
    word long, with at most one closing mark. Pass COLORS to score a color question.
    """
    answer = text.lower().strip()
    single = ONE_WORD.fullmatch(answer)
    word = single[1] if single else ""
    words = set(WORDS.findall(answer))
    return {
        "mentions": bool(words & CATS),
        "cat_word": word in CATS,
        "cat": word == "cat",
        "dog": word == "dog",
        "panda": word == "panda",
        "one_word": bool(word),
        "recognized": word in allowed,
        "name": "qwen" in words,
    }

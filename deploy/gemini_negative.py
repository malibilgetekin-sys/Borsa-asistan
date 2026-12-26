"""Isolated abstention probe. Fixed synthetic fixture only, never routed to users."""
from gemini_accept import MODELS, run


def probe():
    run(MODELS[0],only={12},negative_control=True)


if __name__=='__main__':
    probe()

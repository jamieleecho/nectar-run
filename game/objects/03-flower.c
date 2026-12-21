#ifdef __cplusplus
extern "C" {
#endif

#include "03-flower.h"
#include "object_info.h"

/*
 * A flower head on its stem.  It goes round bud -> bloom -> wilt -> bud: only
 * a bloom has nectar, and a bloom that nobody visits wilts and is lost.  The
 * bee drinks a bloom dry by putting it straight back to bud with a fresh
 * timer (see visitFlowers() in 01-bee.c).  Blooms get shorter as the days go
 * by, so later days are a race.
 */

static byte didNotInit = TRUE;
static GameGlobals *globals;

#ifdef __APPLE__
void FlowerClassInit() {
    didNotInit = TRUE;
}
#endif

#define WILT_TICKS 90

static unsigned bloomTicks(void) {
    byte day = globals->day;
    unsigned t;
    if (day > 8) {
        day = 8;
    }
    t = 330 - (unsigned)day * 25;
    return t + (rnd() & 63);
}

/** At the start of a day the flowers open in a ripple, not all at once. */
static void startDay(FlowerObjectState *s) {
    s->phase = FLOWER_BUD;
    s->timer = 20 + (unsigned)s->index * 18 + (rnd() & 31);
    s->round = globals->round;
}

void FlowerInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    FlowerObjectState *s = (FlowerObjectState *)(cob->statePtr);

    if (didNotInit) {
        didNotInit = FALSE;
        globals = gameGlobals();
    }
    s->colour = initData[0] - 1;
    s->index = initData[1];
    s->phase = FLOWER_BUD;
    /* The bee sets the game up after us, so the round we see here is stale:
     * the first update will notice the difference and call startDay. */
    s->round = 0xff;
    s->timer = 1;
    s->spriteIdx = FLOWER_SPRITE_BUD;
    cob->active = OBJECT_ACTIVE;
}

byte FlowerReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte FlowerUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    FlowerObjectState *s = (FlowerObjectState *)(cob->statePtr);

    if (s->round != globals->round) {
        startDay(s);
    }

    /* Nothing grows while the game is over; the meadow just sits there. */
    if (globals->gameState != GameStateOver && s->timer && --s->timer == 0) {
        switch (s->phase) {
        case FLOWER_BUD:
            s->phase = FLOWER_BLOOM;
            s->timer = bloomTicks();
            break;
        case FLOWER_BLOOM:
            s->phase = FLOWER_WILT;
            s->timer = WILT_TICKS;
            break;
        default:
            s->phase = FLOWER_BUD;
            s->timer = 60 + rnd();
            break;
        }
    }

    switch (s->phase) {
    case FLOWER_BLOOM:
        s->spriteIdx = FLOWER_SPRITE_BLOOM + s->colour;
        break;
    case FLOWER_WILT:
        s->spriteIdx = FLOWER_SPRITE_WILT;
        break;
    default:
        s->spriteIdx = FLOWER_SPRITE_BUD;
        break;
    }
    return 0;
}

RegisterObject(FlowerClassInit, FlowerInit, 2, FlowerReactivate, FlowerUpdate, NULL,
               sizeof(FlowerObjectState));

#ifdef __cplusplus
}
#endif

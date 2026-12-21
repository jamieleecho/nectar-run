#ifdef __cplusplus
extern "C" {
#endif

#include "01-bee.h"
#include "object_info.h"

static byte didNotInit = TRUE;
static GameGlobals *globals;

#ifdef __APPLE__
void BeeClassInit() {
    didNotInit = TRUE;
}
#endif

/** Points for a delivery, in tens, by how many sips were carried home.
 * A full load is worth more than three single trips. */
static const byte deliveryTens[MAX_LOAD + 1] = {0, 5, 15, 30};

static void placeAtHive(DynospriteCOB *cob, BeeObjectState *s) {
    s->x16 = BEE_START_X * 16;
    s->y16 = BEE_START_Y * 16;
    s->vx = 0;
    s->vy = 0;
    s->facing = 0;
    cob->globalX = BEE_START_X;
    cob->globalY = BEE_START_Y;
}

static void recordHighScore(void) {
    byte i;
    for (i = 0; i < 3; i++) {
        if (globals->score[i] != globals->high[i]) {
            if (globals->score[i] > globals->high[i]) {
                globals->high[0] = globals->score[0];
                globals->high[1] = globals->score[1];
                globals->high[2] = globals->score[2];
            }
            return;
        }
    }
}

static void newGame(DynospriteCOB *cob, BeeObjectState *s) {
    globals->gameState = GameStatePlaying;
    globals->lives = START_LIVES;
    globals->score[0] = 0;
    globals->score[1] = 0;
    globals->score[2] = 0;
    globals->day = 1;
    globals->load = 0;
    globals->delivered = 0;
    globals->stung = 0;
    globals->invuln = INVULN_TICKS;
    globals->stateTimer = 0;
    globals->round++;
    placeAtHive(cob, s);
}

void BeeInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    BeeObjectState *s = (BeeObjectState *)(cob->statePtr);

    if (didNotInit) {
        didNotInit = FALSE;
        globals = gameGlobals();
    }

    if (globals->magic0 != GLOBALS_MAGIC0 || globals->magic1 != GLOBALS_MAGIC1) {
        globals->magic0 = GLOBALS_MAGIC0;
        globals->magic1 = GLOBALS_MAGIC1;
        globals->high[0] = 0;
        globals->high[1] = 0;
        globals->high[2] = 0;
        globals->rng = 0xb33f;
        globals->round = 0;
    }
    if (globals->rng == 0) {
        globals->rng = 0xb33f;
    }
    globals->initialized = 1;
    s->flap = 0;
    newGame(cob, s);
    s->spriteIdx = BEE_SPRITE_RIGHT;
    cob->active = OBJECT_ACTIVE;
}

byte BeeReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

/** Eases a velocity toward zero when its stick is let go. */
static int drag(int v) {
    if (v > 0) {
        v -= (v + 3) >> 2;
    } else if (v < 0) {
        v += ((-v) + 3) >> 2;
    }
    return v;
}

static int clampSpeed(int v, int max) {
    if (v > max) {
        return max;
    }
    if (v < -max) {
        return -max;
    }
    return v;
}

/** Moves the bee by its velocity and keeps it inside the field. */
static void move(DynospriteCOB *cob, BeeObjectState *s) {
    s->x16 += s->vx;
    s->y16 += s->vy;
    if (s->x16 < FIELD_X0 * 16) {
        s->x16 = FIELD_X0 * 16;
        s->vx = 0;
    } else if (s->x16 > FIELD_X1 * 16) {
        s->x16 = FIELD_X1 * 16;
        s->vx = 0;
    }
    if (s->y16 < FIELD_Y0 * 16) {
        s->y16 = FIELD_Y0 * 16;
        s->vy = 0;
    } else if (s->y16 > FIELD_Y1 * 16) {
        s->y16 = FIELD_Y1 * 16;
        s->vy = 0;
    }
    cob->globalX = (unsigned)s->x16 >> 4;
    cob->globalY = (unsigned)s->y16 >> 4;
}

static void steer(BeeObjectState *s) {
    byte jx = DynospriteDirectPageGlobalsPtr->Input_JoystickX;
    byte jy = DynospriteDirectPageGlobalsPtr->Input_JoystickY;

    if (jx < 20) {
        s->vx = clampSpeed(s->vx - BEE_ACCEL, BEE_MAX_SPEED);
        s->facing = 1;
    } else if (jx > 44) {
        s->vx = clampSpeed(s->vx + BEE_ACCEL, BEE_MAX_SPEED);
        s->facing = 0;
    } else {
        s->vx = drag(s->vx);
    }
    if (jy < 20) {
        s->vy = clampSpeed(s->vy - BEE_ACCEL, BEE_MAX_SPEED);
    } else if (jy > 44) {
        s->vy = clampSpeed(s->vy + BEE_ACCEL, BEE_MAX_SPEED);
    } else {
        s->vy = drag(s->vy);
    }
}

static byte near(unsigned a, unsigned b, byte d) {
    unsigned diff = (a > b) ? a - b : b - a;
    return diff < d;
}

/** Sips from any bloom the bee is touching, if it has room. */
static void visitFlowers(DynospriteCOB *cob) {
    DynospriteCOB *obj = DynospriteDirectPageGlobalsPtr->Obj_CurrentTablePtr;
    DynospriteCOB *endObj = obj + DynospriteDirectPageGlobalsPtr->Obj_NumCurrent;

    if (globals->load >= MAX_LOAD) {
        return;
    }
    for (; obj < endObj; obj++) {
        if (obj->groupIdx == FLOWER_GROUP_IDX) {
            FlowerObjectState *f = (FlowerObjectState *)obj->statePtr;
            if (f->phase == FLOWER_BLOOM &&
                near(cob->globalX, obj->globalX + FLOWER_HEAD / 2, SIP_DX) &&
                near(cob->globalY, obj->globalY + FLOWER_HEAD / 2, SIP_DY)) {
                /* Drunk dry: it closes up and grows its nectar back. */
                f->phase = FLOWER_BUD;
                f->timer = 150 + rnd();
                globals->load++;
                scoreTens(1);
                PlaySound(SOUND_SIP);
                return;
            }
        }
    }
}

static void visitHive(DynospriteCOB *cob) {
    byte load = globals->load;
    if (!load || !near(cob->globalX, HIVE_X, HIVE_DX) ||
        !near(cob->globalY, HIVE_Y, HIVE_DY)) {
        return;
    }
    scoreTens(deliveryTens[load]);
    globals->load = 0;
    globals->delivered += load;
    if (globals->delivered >= DAY_QUOTA) {
        /* A new day: a bonus, maybe a life, another wasp, faster wasps. */
        globals->delivered = 0;
        if (globals->day < 99) {
            globals->day++;
        }
        scoreTens(globals->day < 9 ? (byte)(globals->day * 10) : 90);
        if (globals->lives < MAX_LIVES && (globals->day & 1)) {
            globals->lives++;
        }
        globals->gameState = GameStateNewDay;
        globals->stateTimer = NEWDAY_TICKS;
        globals->round++;
        PlaySound(SOUND_NEWDAY);
    } else {
        PlaySound(SOUND_DEPOSIT);
    }
}

byte BeeUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    BeeObjectState *s = (BeeObjectState *)(cob->statePtr);
    byte state = globals->gameState;

    globals->tick++;
    /* Stir the generator with the player's own timing. */
    if (DynospriteDirectPageGlobalsPtr->Input_JoystickX != 32) {
        rnd();
    }

    /* BREAK gives up and goes back to the title screen. */
    if (keyDown(NR_KEY_BREAK)) {
        recordHighScore();
        return 0xff;
    }

    if (state == GameStateOver) {
        if (globals->stateTimer) {
            globals->stateTimer--;
        } else if (firePressed()) {
            newGame(cob, s);
            cob->active = OBJECT_ACTIVE;
            return 0;
        }
        cob->active = OBJECT_UPDATE_ACTIVE;
        return 0;
    }

    if (state == GameStateStung) {
        /* Tumble: fall away and drift, then come back at the hive. */
        s->vy = clampSpeed(s->vy + 3, 48);
        s->vx = drag(s->vx);
        move(cob, s);
        s->spriteIdx = BEE_SPRITE_HURT;
        /* Seen tumbling, then flickering out just before the respawn. */
        cob->active = (globals->stateTimer > 16 || (globals->stateTimer & 2))
                          ? OBJECT_ACTIVE
                          : OBJECT_UPDATE_ACTIVE;
        if (--globals->stateTimer == 0) {
            if (globals->lives == 0) {
                recordHighScore();
                globals->gameState = GameStateOver;
                globals->stateTimer = OVER_HOLD_TICKS;
                PlaySound(SOUND_GAMEOVER);
                cob->active = OBJECT_UPDATE_ACTIVE;
            } else {
                globals->gameState = GameStatePlaying;
                globals->invuln = INVULN_TICKS;
                placeAtHive(cob, s);
            }
        }
        return 0;
    }

    if (state == GameStateNewDay) {
        if (--globals->stateTimer == 0) {
            globals->gameState = GameStatePlaying;
        }
    }

    steer(s);
    move(cob, s);
    globals->beeX = cob->globalX;
    globals->beeY = cob->globalY;

    visitFlowers(cob);
    visitHive(cob);

    if (globals->stung) {
        globals->stung = 0;
        if (!globals->invuln && globals->gameState == GameStatePlaying) {
            globals->lives--;
            globals->load = 0;
            globals->gameState = GameStateStung;
            globals->stateTimer = STUNG_TICKS;
            s->vy = -24; /* a little hop before the fall */
            PlaySound(SOUND_STING);
            return 0;
        }
    }

    /* Wings beat every other tick. */
    s->flap++;
    s->spriteIdx = (s->facing ? BEE_SPRITE_LEFT : BEE_SPRITE_RIGHT) + ((s->flap >> 1) & 1);

    if (globals->invuln) {
        globals->invuln--;
        cob->active = (globals->invuln & 4) ? OBJECT_UPDATE_ACTIVE : OBJECT_ACTIVE;
    } else {
        cob->active = OBJECT_ACTIVE;
    }
    return 0;
}

RegisterObject(BeeClassInit, BeeInit, 1, BeeReactivate, BeeUpdate, NULL,
               sizeof(BeeObjectState));

#ifdef __cplusplus
}
#endif

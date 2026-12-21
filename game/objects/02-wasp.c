#ifdef __cplusplus
extern "C" {
#endif

#include "02-wasp.h"
#include "object_info.h"

static byte didNotInit = TRUE;
static GameGlobals *globals;

#ifdef __APPLE__
void WaspClassInit() {
    didNotInit = TRUE;
}
#endif

static void goHome(DynospriteCOB *cob, WaspObjectState *s) {
    s->x16 = (int)(waspHomeX[s->index] * 16);
    s->y16 = (int)(waspHomeY[s->index] * 16);
    s->vx = 0;
    s->vy = 0;
    cob->globalX = waspHomeX[s->index];
    cob->globalY = waspHomeY[s->index];
}

void WaspInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    WaspObjectState *s = (WaspObjectState *)(cob->statePtr);

    if (didNotInit) {
        didNotInit = FALSE;
        globals = gameGlobals();
    }
    s->index = initData[0];
    s->round = globals->round;
    s->rest = 0;
    s->flap = s->index;
    s->spriteIdx = WASP_SPRITE_LEFT;
    goHome(cob, s);
    cob->active = OBJECT_UPDATE_ACTIVE;
}

byte WaspReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

static int towards(int v, int d, byte accel, int max) {
    if (d > 2) {
        v += accel;
    } else if (d < -2) {
        v -= accel;
    } else if (v > 0) {
        v--;
    } else if (v < 0) {
        v++;
    }
    if (v > max) {
        return max;
    }
    if (v < -max) {
        return -max;
    }
    return v;
}

static int iabs(int v) {
    return v < 0 ? -v : v;
}

byte WaspUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    WaspObjectState *s = (WaspObjectState *)(cob->statePtr);
    byte state = globals->gameState;
    int tx, ty, dx, dy, max;
    byte day = globals->day;

    if (s->round != globals->round) {
        /* A new game or a new day: back to the nest and wait a while, each
         * wasp a little longer than the one before. */
        s->round = globals->round;
        s->rest = 60 + s->index * 40;
        goHome(cob, s);
    }

    if (s->index >= waspsForDay(day) || state == GameStateOver) {
        cob->active = OBJECT_UPDATE_ACTIVE;
        return 0;
    }

    if (s->rest) {
        s->rest--;
    }

    /* Hunt the bee, or go home if there is nothing to hunt. */
    if (state == GameStatePlaying && !s->rest && !globals->invuln) {
        tx = (int)globals->beeX;
        ty = (int)globals->beeY;
        /* The second and third wasps aim off to either side of the bee, so
         * the three of them close in like a net instead of in single file. */
        if (s->index == 1) {
            ty -= 18;
        } else if (s->index == 2) {
            ty += 18;
        }
    } else {
        tx = (int)waspHomeX[s->index];
        ty = (int)waspHomeY[s->index];
    }

    max = WASP_BASE_SPEED + (int)(day > 7 ? 7 : day) * WASP_SPEED_PER_DAY;
    if (max > WASP_MAX_SPEED) {
        max = WASP_MAX_SPEED;
    }
    dx = tx - ((int)((unsigned)s->x16 >> 4));
    dy = ty - ((int)((unsigned)s->y16 >> 4));
    s->vx = towards(s->vx, dx, WASP_ACCEL, max);
    s->vy = towards(s->vy, dy, WASP_ACCEL, max);

    /* A wasp buzzes: a little vertical jitter, out of step with the others. */
    s->flap++;
    s->y16 += ((s->flap + s->index * 3) & 8) ? 4 : -4;

    s->x16 += s->vx;
    s->y16 += s->vy;

    /* Stay out of the oak's shade.  Push out by the shorter way. */
    {
        int x = (int)((unsigned)s->x16 >> 4);
        int y = (int)((unsigned)s->y16 >> 4);
        if (x > SAFE_X0 && x < SAFE_X1 && y > SAFE_Y0 && y < SAFE_Y1) {
            int right = SAFE_X1 - x;
            int down = SAFE_Y1 - y;
            int up = y - SAFE_Y0;
            if (right <= down && right <= up) {
                s->x16 = SAFE_X1 * 16;
                if (s->vx < 0) {
                    s->vx = 0;
                }
            } else if (down <= up) {
                s->y16 = SAFE_Y1 * 16;
                if (s->vy < 0) {
                    s->vy = 0;
                }
            } else {
                s->y16 = SAFE_Y0 * 16;
                if (s->vy > 0) {
                    s->vy = 0;
                }
            }
        }
    }

    if (s->x16 < FIELD_X0 * 16) {
        s->x16 = FIELD_X0 * 16;
    } else if (s->x16 > FIELD_X1 * 16) {
        s->x16 = FIELD_X1 * 16;
    }
    if (s->y16 < FIELD_Y0 * 16) {
        s->y16 = FIELD_Y0 * 16;
    } else if (s->y16 > FIELD_Y1 * 16) {
        s->y16 = FIELD_Y1 * 16;
    }
    cob->globalX = (unsigned)s->x16 >> 4;
    cob->globalY = (unsigned)s->y16 >> 4;

    /* The sting.  The bee decides whether it counts. */
    if (state == GameStatePlaying && !globals->invuln) {
        dx = (int)cob->globalX - (int)globals->beeX;
        dy = (int)cob->globalY - (int)globals->beeY;
        if (iabs(dx) < STING_DX && iabs(dy) < STING_DY) {
            globals->stung = 1;
            s->rest = 90;
        }
    }

    s->spriteIdx = (s->vx < 0 ? WASP_SPRITE_LEFT : WASP_SPRITE_RIGHT) + ((s->flap >> 1) & 1);
    cob->active = OBJECT_ACTIVE;
    return 0;
}

RegisterObject(WaspClassInit, WaspInit, 1, WaspReactivate, WaspUpdate, NULL,
               sizeof(WaspObjectState));

#ifdef __cplusplus
}
#endif

#ifdef __cplusplus
extern "C" {
#endif

#include "04-hud.h"
#include "object_info.h"

/*
 * These sprites are opaque cells that save no background and carry no erase
 * code, and they never move.  So each only needs drawing twice -- once into
 * each of the two buffers -- and then not again until what it shows changes.
 * A blank cell is drawn rather than nothing, because nothing would leave the
 * last figure on the screen for good.  The camera never moves in this game,
 * which is what makes all of that safe.
 */
#define BUFFERS 2

static byte didNotInit = TRUE;
static GameGlobals *globals;

#ifdef __APPLE__
void HudClassInit() {
    didNotInit = TRUE;
}
#endif

void HudInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    HudObjectState *s = (HudObjectState *)(cob->statePtr);

    if (didNotInit) {
        didNotInit = FALSE;
        globals = gameGlobals();
    }
    s->kind = initData[0];
    s->column = initData[1];
    s->redraw = BUFFERS;
    /* Start on a sprite of the same size as the ones this cell will show:
     * neither saves the background, so a bigger one drawn even once would
     * leave its edges on the screen. */
    switch (s->kind) {
    case HUD_PIP:
        s->spriteIdx = HUD_SPRITE_PIP_EMPTY;
        break;
    case HUD_LIFE:
        s->spriteIdx = HUD_SPRITE_LIFE_BLANK;
        break;
    default:
        s->spriteIdx = HUD_SPRITE_BLANK;
        break;
    }
    cob->active = OBJECT_ACTIVE;
}

byte HudReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

static byte bcdDigit(const byte *digits, byte column) {
    byte packed = digits[column >> 1];
    return (column & 1) ? (packed & 0x0f) : (packed >> 4);
}

byte HudUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    HudObjectState *s = (HudObjectState *)(cob->statePtr);
    byte idx;

    switch (s->kind) {
    case HUD_SCORE:
        idx = HUD_INK_SCORE + bcdDigit(globals->score, s->column);
        break;
    case HUD_HIGH:
        idx = HUD_INK_HIGH + bcdDigit(globals->high, s->column);
        break;
    case HUD_DAY: {
        byte day = globals->day;
        byte tens = 0;
        while (day >= 10) {
            day -= 10;
            tens++;
        }
        if (s->column == 0) {
            idx = tens ? (byte)(HUD_INK_DAY + tens) : HUD_SPRITE_BLANK;
        } else {
            idx = HUD_INK_DAY + day;
        }
        break;
    }
    case HUD_PIP:
        idx = (s->column < globals->load) ? HUD_SPRITE_PIP_FULL : HUD_SPRITE_PIP_EMPTY;
        break;
    default:
        idx = (s->column < globals->lives) ? HUD_SPRITE_LIFE : HUD_SPRITE_LIFE_BLANK;
        break;
    }

    if (s->spriteIdx != idx) {
        s->spriteIdx = idx;
        s->redraw = BUFFERS;
    }
    if (s->redraw) {
        s->redraw--;
        cob->active = OBJECT_ACTIVE;
    } else {
        cob->active = OBJECT_UPDATE_ACTIVE;
    }
    return 0;
}

RegisterObject(HudClassInit, HudInit, 2, HudReactivate, HudUpdate, NULL,
               sizeof(HudObjectState));

#ifdef __cplusplus
}
#endif

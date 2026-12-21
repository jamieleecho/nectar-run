#ifdef __cplusplus
extern "C" {
#endif

#include "05-banner.h"
#include "object_info.h"

static byte didNotInit = TRUE;
static GameGlobals *globals;

#ifdef __APPLE__
void BannerClassInit() {
    didNotInit = TRUE;
}
#endif

void BannerInit(DynospriteCOB *cob, DynospriteODT *odt, byte *initData) {
    BannerObjectState *s = (BannerObjectState *)(cob->statePtr);

    if (didNotInit) {
        didNotInit = FALSE;
        globals = gameGlobals();
    }
    s->which = initData[0];
    s->spriteIdx = s->which;
    cob->active = OBJECT_UPDATE_ACTIVE;
}

byte BannerReactivate(DynospriteCOB *cob, DynospriteODT *odt) {
    return 0;
}

byte BannerUpdate(DynospriteCOB *cob, DynospriteODT *odt) {
    BannerObjectState *s = (BannerObjectState *)(cob->statePtr);
    byte state = globals->gameState;
    byte show = FALSE;

    switch (s->which) {
    case BANNER_GAME_OVER:
        show = (state == GameStateOver);
        break;
    case BANNER_NEW_DAY:
        show = (state == GameStateNewDay);
        break;
    default:
        show = (state == GameStateOver) && !globals->stateTimer &&
               (globals->tick & 16);
        break;
    }
    /* These save their background, so the engine puts the meadow back the
     * moment one stops being drawn. */
    cob->active = show ? OBJECT_ACTIVE : OBJECT_UPDATE_ACTIVE;
    return 0;
}

RegisterObject(BannerClassInit, BannerInit, 1, BannerReactivate, BannerUpdate, NULL,
               sizeof(BannerObjectState));

#ifdef __cplusplus
}
#endif

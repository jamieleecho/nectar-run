#ifdef DynospriteObject_DataDefinition

/** sizeof(HudObjectState) */
#define DynospriteObject_DataSize 4

/** Two bytes of init data: which read-out (HUD_* in meadow_data.h), and
 * which column of it. */
#define DynospriteObject_InitSize 2

#else

#ifndef _04_hud_h
#define _04_hud_h

#include "dynosprite.h"

/** One cell of the read-outs along the top of the screen. */
typedef struct HudObjectState {
    byte spriteIdx; /* must be first */
    byte kind;
    byte column;
    byte redraw; /* buffers still to be painted with the current sprite */
} HudObjectState;

#endif /* _04_hud_h */

#endif /* DynospriteObject_DataDefinition */

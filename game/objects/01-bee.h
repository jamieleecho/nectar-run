#ifdef DynospriteObject_DataDefinition

/** sizeof(BeeObjectState).  Never understate it: the engine packs object
 * states back to back, so an overrun corrupts the next object. */
#define DynospriteObject_DataSize 11

/** One byte of init data, unused. */
#define DynospriteObject_InitSize 1

#else

#ifndef _01_bee_h
#define _01_bee_h

#include "dynosprite.h"

/**
 * The player.  The bee also runs the game: it owns GameGlobals, sets a new
 * game up, and moves the game from state to state.  Whole pixels of its
 * position live in globalX/globalY (its centre); x16/y16 carry sixteenths.
 */
typedef struct BeeObjectState {
    byte spriteIdx; /* must be first */
    byte facing;    /* 0 right, 1 left */
    byte flap;
    int x16;
    int y16;
    int vx; /* sixteenths of a pixel per tick */
    int vy;
} BeeObjectState;

#endif /* _01_bee_h */

#endif /* DynospriteObject_DataDefinition */

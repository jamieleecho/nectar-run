#ifdef DynospriteObject_DataDefinition

/** sizeof(WaspObjectState) */
#define DynospriteObject_DataSize 13

/** One byte of init data: which wasp this is, 0..NUM_WASPS-1. */
#define DynospriteObject_InitSize 1

#else

#ifndef _02_wasp_h
#define _02_wasp_h

#include "dynosprite.h"

/**
 * A wasp.  One comes out on the first day, two on the second, three after
 * that, and they get faster each day.  They hunt the bee by steering at it
 * with limited acceleration, so a sharp turn shakes them off, and they will
 * not follow it into the shade of the oak around the hive.
 */
typedef struct WaspObjectState {
    byte spriteIdx; /* must be first */
    byte index;
    byte round;
    byte rest; /* ticks to stay away after a sting or at the start of a day */
    byte flap;
    int x16;
    int y16;
    int vx;
    int vy;
} WaspObjectState;

#endif /* _02_wasp_h */

#endif /* DynospriteObject_DataDefinition */

#ifdef DynospriteObject_DataDefinition

/** sizeof(BannerObjectState) */
#define DynospriteObject_DataSize 2

/** One byte of init data: which banner (BANNER_* in object_info.h). */
#define DynospriteObject_InitSize 1

#else

#ifndef _05_banner_h
#define _05_banner_h

#include "dynosprite.h"

/** A line of big text across the middle of the meadow. */
typedef struct BannerObjectState {
    byte spriteIdx; /* must be first */
    byte which;
} BannerObjectState;

#endif /* _05_banner_h */

#endif /* DynospriteObject_DataDefinition */

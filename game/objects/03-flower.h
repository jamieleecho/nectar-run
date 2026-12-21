#ifdef DynospriteObject_DataDefinition

/** sizeof(FlowerObjectState), which lives in object_info.h so the bee can
 * read it too. */
#define DynospriteObject_DataSize 7

/** Two bytes of init data: bloom colour (1-based), and the flower's index. */
#define DynospriteObject_InitSize 2

#else

#ifndef _03_flower_h
#define _03_flower_h

#include "dynosprite.h"

#endif /* _03_flower_h */

#endif /* DynospriteObject_DataDefinition */

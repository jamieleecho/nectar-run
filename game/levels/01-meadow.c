#ifdef __cplusplus
extern "C" {
#endif

#include <coco.h>

#include "dynosprite.h"
#include "../objects/object_info.h"
#include "../shared/sequencer.h"

/*
 * The meadow never scrolls: the camera sits at the top-left of a world one
 * tile row taller than the screen.  All this file really does is play the
 * tune, which is an original little two-voice thing in C major: a melody
 * over a root-and-fifth bass, eight bars, one tick to the eighth note.
 */

static word melody_notes[] = {12845, 10801, 12845, 14418, 12845, 10801, 9623, 8573,
                              10801, 12845, 14418, 14418, 17146, 16183, 14418, 12845,
                              10801, 0, 11444, 14418, 17146, 14418, 12845, 11444,
                              10801, 8573, 10801, 9623, 10801, 11444, 10801, 9623,
                              8092, 8573, 0, 0};
static byte melody_durs[] = {2, 1, 1, 2, 2, 1, 1, 2, 2, 2, 1, 1, 2, 1, 1, 2, 4, 4,
                             2, 2, 2, 2, 1, 1, 2, 2, 2, 1, 1, 2, 1, 1, 2, 4, 4, 0};
static word bass_notes[] = {4286, 3211, 4286, 3211, 2861, 4286, 4286, 3211,
                            2861, 3604, 4286, 3211, 3211, 4811, 4286, 3211, 0};
static byte bass_durs[] = {4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 0};

/* 60Hz fields per tick: an eighth note is 0.13s. */
#define TEMPO 8

void MeadowInit(void) {
    seq_playing = 0;
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = 0;
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = 0;
}

byte MeadowCalculateBkgrndNewXY(void) {
    if (gameGlobals()->gameState == GameStateOver) {
        SequencerStop();
    } else {
        if (!seq_playing) {
            MusicSetWavePulseQuiet0();
            MusicSetWaveTriangle1();
            SequencerPlay(melody_notes, melody_durs, bass_notes, bass_durs,
                          NULL, NULL, TEMPO);
        }
        SequencerTick();
    }
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewX = 0;
    DynospriteDirectPageGlobalsPtr->Gfx_BkgrndNewY = 0;
    return 0;
}

RegisterLevel(MeadowInit, MeadowCalculateBkgrndNewXY);

#ifdef __cplusplus
}
#endif

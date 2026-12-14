// Segnaposto per rad_iecdevice.cpp (supporto IECBuddy), che non si compila dai sorgenti
// pubblicati: manca la cartella Printer/ (drv-nl10.h). Con IECDevicePresent = 0 il resto
// del firmware si comporta come senza IECBuddy collegato (REU, GeoRAM, PRG, VSF, menu).
#include "rad_iecdevice.h"

int iecDevDriveLetter = 8;
int IECDevicePresent = 0;

u32 nSyncFileOnDevice = 0;
IECSYNCFILE syncFileOnDevice[ MAX_SYNC_FILES ];
u32 nSyncFileChanges = 0;
IECSYNCFILE syncFileChanges[ MAX_SYNC_FILES ];
u32 nRemoveFiles = 0;
IECSYNCFILE syncRemoveFiles[ MAX_SYNC_FILES ];
IECSYNCFILE iecFiles[ MAX_SYNC_FILES ];
int iecBytesFree = 0, iecNumFiles = 0;
u32 nSyncFileFavorites = 0;
IECSYNCFILE syncFileFavorites[ MAX_SYNC_FILES ];

void initSerialOverUSB_IECDevice( CInterruptSystem *, CTimer *, CDeviceNameService *, bool ) { IECDevicePresent = 0; }
void getIECUpdateStatistics() {}
int getPrint() { return 0; }
void markSyncFilesRAD() {}
void printIECDeviceScreen( IECSYNCFILE *, u32, u32, int ) {}
u32 handleKeyIECDeviceScreen( int ) { return 0; }

s32 indexOfSyncFile_FileNameSize( IECSYNCFILE *, u32, const char *, u32 ) { return -1; }
s32 indexOfSyncFile_FileNameOnly( IECSYNCFILE *, u32, const char * ) { return -1; }
s32 addSyncFile( IECSYNCFILE *, u32 *, const char *, const char *, const char *, u32, u32 ) { return -1; }
s32 removeSyncFile( IECSYNCFILE *, u32 *, const char *, const char *, const char *, u32 ) { return -1; }
s32 removeSyncFile_FileNameOnly( IECSYNCFILE *, u32 *, const char *, u32 ) { return -1; }

// toupper: questa configurazione (STDLIB_SUPPORT=1) non collega la libc
extern "C" int toupper( int c ) { return ( c >= 'a' && c <= 'z' ) ? c - 32 : c; }

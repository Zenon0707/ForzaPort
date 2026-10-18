#include "features.h"
#include "logging.h"
#include "support.h"

typedef struct {
    const char *data;
    uintptr_t reserved;
    size_t length, capacity;
} BorrowedGameString;

typedef unsigned char (*ResolveFile)(void *, void **, void *, const void *, unsigned char,
                                     unsigned char, unsigned char, void **, unsigned char);
typedef void *(*Allocate)(size_t);
typedef void *(*ConstructVolume)(void *, const void *, unsigned char);
typedef void (*Reference)(void *);
typedef unsigned char (*MountVolume)(void *, const void *, void **, unsigned, unsigned char,
                                     unsigned char, const void *);
typedef void (*SortVolumes)(void *);
typedef unsigned char (*FileExists)(void *, const BorrowedGameString *);

static unsigned char *image;
static ResolveFile original_resolve;
static Allocate allocate;
static ConstructVolume construct_volume;
static FileExists original_exists;
typedef void **(*NativeFolderOpen)(void *, void **, const BorrowedGameString *, unsigned, unsigned char);
static NativeFolderOpen original_open;
static void **folder_open(void *volume, void **output, const BorrowedGameString *path, unsigned flags, unsigned char extra) {
    NativeFolderOpen opener = original_open;
    void *owner = volume;
    BorrowedGameString absolute;
    char prefix[12];
    if (memory_read(path, &absolute, sizeof(absolute)) && absolute.length >= 12) {
        const void *source = absolute.capacity < 16 ? (const void *)path : absolute.data;
        if (memory_read(source, prefix, sizeof(prefix)) &&
            (prefix[0] == 'g' || prefix[0] == 'G') &&
            (prefix[1] == 'a' || prefix[1] == 'A') &&
            (prefix[2] == 'm' || prefix[2] == 'M') &&
            (prefix[3] == 'e' || prefix[3] == 'E') && prefix[4] == ':' && prefix[5] == '\\' &&
            (prefix[6] == 'm' || prefix[6] == 'M') &&
            (prefix[7] == 'e' || prefix[7] == 'E') &&
            (prefix[8] == 'd' || prefix[8] == 'D') &&
            (prefix[9] == 'i' || prefix[9] == 'I') &&
            (prefix[10] == 'a' || prefix[10] == 'A') && prefix[11] == '\\') {
            void *filesystem = NULL;
            if (memory_read(image + 0x36614f0, &filesystem, sizeof(filesystem)) && filesystem) {
                owner = filesystem;
                opener = (NativeFolderOpen)(image + 0x11ed8a0);
            }
        }
    }
    void **result = opener(owner, output, path, flags, extra);
    BorrowedGameString value;
    if (memory_read(path, &value, sizeof(value)) && value.length > 0 && value.length < 700) {
        char name[720];
        const void *source = value.capacity < 16 ? (const void *)path : value.data;
        if (memory_read(source, name, value.length)) {
            name[value.length] = 0;
            if (text_find(name, value.length, "registration") || text_find(name, value.length, "corrado")) {
                static volatile LONG count;
                if (InterlockedIncrement(&count) <= 500) {
                    void *file = NULL; memory_read(output, &file, sizeof(file));
                    char line[768]; size_t i = 0;
                    const char *prefix = file ? "CAROPEN OK " : "CAROPEN FAILED ";
                    while (*prefix) line[i++] = *prefix++;
                    for (size_t n = 0; n < value.length; ++n) line[i++] = name[n];
                    line[i++] = '\r'; line[i++] = '\n'; line[i] = 0; log_append(line);
                }
            }
        }
    }
    return result;
}

static void *folder_vtable[1 + 0x1f0 / sizeof(void *)];
static volatile LONG mount_state;
static unsigned char original_pointer[8], callback_pointer[8];
static const unsigned char *const accepted[] = {original_pointer, callback_pointer};

static BorrowedGameString borrowed_string(const char *text) {
    return (BorrowedGameString){text, 0, text_length(text), 31};
}

static unsigned char folder_file_exists(void *volume, const BorrowedGameString *path) {
    const char *text = path->capacity < 16 ? (const char *)path : path->data;
    // Archive selectors such as <*>0 are virtual paths, not disk filenames.
    for (size_t index = 0; index < path->length; ++index) {
        unsigned char character = (unsigned char)text[index];
        if (character < 32 || character == '<' || character == '>' || character == '*' ||
            character == '?' || character == '"' || character == '|') {
            return 0;
        }
    }
    return original_exists(volume, path);
}

static int mount_folder(void *filesystem, const char *folder, unsigned priority) {
    void *storage = allocate(0x50);
    if (!storage) {
        return 0;
    }
    BorrowedGameString source = borrowed_string(folder);
    BorrowedGameString destination = borrowed_string("game:\\media\\");
    void *volume = construct_volume(storage, &source, 1);
    *(void ***)volume = folder_vtable + 1;
    void **methods = *(void ***)volume;
    ((Reference)methods[0x10 / 8])(volume);
    void **filesystem_methods = *(void ***)filesystem;
    // Native mounts retain the volume. Do not enable hash-manifest filtering.
    int mounted = ((MountVolume)filesystem_methods[0x1e8 / 8])(filesystem, &destination, &volume,
                                                               priority, 0, 0, 0);
    ((Reference)methods[0x18 / 8])(volume);
    return mounted;
}

static void ensure_folders_mounted(void *filesystem) {
    void *root;
    if (!memory_read((unsigned char *)filesystem + 0x68, &root, sizeof(root)) || !root ||
        InterlockedCompareExchange(&mount_state, 1, 0) != 0) {
        return;
    }
    int override = mount_folder(filesystem, "game:\\mediaoverride\\", 0x7ffffffe);
    int pc = mount_folder(filesystem, "game:\\mediapc\\", 0x7ffffffd);
    void **methods = *(void ***)filesystem;
    ((SortVolumes)methods[0x1f8 / 8])(filesystem);
    InterlockedExchange(&mount_state, 2);
    log_append(override && pc ? "FILES: mediaoverride > mediapc > original "
                                "assets; native folder mounts ready.\r\n"
                              : "FILES: an override mount failed; original asset "
                                "lookup remains available.\r\n");
}

static unsigned char resolve_file(void *filesystem, void **volume, void *relative_path,
                                  const void *path, unsigned char flag1, unsigned char flag2,
                                  unsigned char flag3, void **mount, unsigned char flag4) {
    ensure_folders_mounted(filesystem);
    return original_resolve(filesystem, volume, relative_path, path, flag1, flag2, flag3, mount,
                            flag4);
}

PatchDefinition media_overrides_hook_patch = {0x2e6ef28,
                                              0,
                                              8,
                                              GROUP_MEDIA_OVERRIDES,
                                              "media_override_native_resolver",
                                              original_pointer,
                                              callback_pointer,
                                              callback_pointer,
                                              accepted,
                                              2};


/* Generated data, not per-car code: body, part enum, old ID, new ID. */
typedef struct { uint32_t body, kind, old_id, new_id; } BodyPartMap;
static BodyPartMap body_maps[4096];
static uint32_t body_map_count;
typedef void *(*BodyPartRecord)(void *, void **, int, int, int);
static BodyPartRecord original_body_record;
static void *body_part_record(void *output, void **database, int kind, int body, int part) {
    for (uint32_t i = 0; i < body_map_count; ++i) {
        const BodyPartMap *m = &body_maps[i];
        if (m->body == (uint32_t)body && m->kind == (uint32_t)kind && m->old_id == (uint32_t)part) {
            part = (int)m->new_id;
            log_append("BODYMAP: translated selected body-part ID.\r\n");
            break;
        }
    }
    BodyPartRecord native=kind<30?(BodyPartRecord)(image+0x1048990):kind<34?(BodyPartRecord)(image+0x1048640):original_body_record;
    return native(output, database, kind, body, part);
}
static void prepare_body_part_maps(unsigned char *base) {
    static wchar_t filename[PATH_CAPACITY];
    DWORD length = GetModuleFileNameW(NULL, filename, ARRAY_COUNT(filename));
    if (!length || length >= ARRAY_COUNT(filename)) return;
    while (length && filename[length-1] != L'\\' && filename[length-1] != L'/') --length;
    const wchar_t suffix[] = L"body-part-remap.bin";
    if (length + ARRAY_COUNT(suffix) > ARRAY_COUNT(filename)) return;
    memory_copy(filename+length,suffix,sizeof(suffix));
    HANDLE f=CreateFileW(filename,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if (f==INVALID_HANDLE_VALUE) return;
    uint32_t header[2]; DWORD got=0;
    int valid=ReadFile(f,header,sizeof(header),&got,NULL) && got==sizeof(header) &&
        header[0]==0x31525042 && header[1]>0 && header[1]<=ARRAY_COUNT(body_maps) &&
        GetFileSize(f,NULL)==sizeof(header)+header[1]*sizeof(BodyPartMap);
    if(valid)valid=ReadFile(f,body_maps,header[1]*sizeof(BodyPartMap),&got,NULL) && got==header[1]*sizeof(BodyPartMap);
    CloseHandle(f);
    if(!valid){log_append("BODYMAP: refused invalid mapping file.\r\n");return;}
    for(uint32_t i=0;i<header[1];++i){
        BodyPartMap *m=&body_maps[i];
        if(!m->body || m->kind<12 || m->kind>41 || !m->old_id || !m->new_id){valid=0;break;}
        for(uint32_t j=0;j<i;++j)if(body_maps[j].body==m->body && body_maps[j].kind==m->kind && body_maps[j].old_id==m->old_id)valid=0;
    }
    unsigned char expected[]={0xe8,0x48,0x12,0xff,0xff};
    unsigned char padding[16];for(unsigned i=0;i<sizeof(padding);++i)padding[i]=0xcc;
    if(!valid || !memory_equal(base+0x1056d53,expected,sizeof(expected)) || !memory_equal(base+0x1c33a10,padding,sizeof(padding))){log_append("BODYMAP: refused unexpected call/thunk bytes or mapping.\r\n");return;}
    DWORD cp,tp,unused;
    if(!VirtualProtect(base+0x1c33a10,16,PAGE_EXECUTE_READWRITE,&tp))return;
    if(!VirtualProtect(base+0x1056d53,5,PAGE_EXECUTE_READWRITE,&cp)){VirtualProtect(base+0x1c33a10,16,tp,&unused);return;}
    original_body_record=(BodyPartRecord)(base+0x1047fa0);
    unsigned char jump[]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};
    uintptr_t callback=(uintptr_t)body_part_record;memory_copy(jump+2,&callback,8);
    unsigned char call[5]={0xe8,0,0,0,0};int32_t relative=(int32_t)(0x1c33a10-(0x1056d53+5));memory_copy(call+1,&relative,4);
    /* Engine and drivetrain record constructors share the five-argument ABI. */
    const uint32_t sites[]={0x1056a12,0x1056c42};const uint32_t caves[]={0x1b9dd30,0x1b9dcc0};
    const unsigned char expected_calls[2][5]={{0xe8,0x79,0x1f,0xff,0xff},{0xe8,0xf9,0x19,0xff,0xff}};
    for(unsigned k=0;k<2;++k)if(!memory_equal(base+sites[k],expected_calls[k],5)||!memory_equal(base+caves[k],padding,16)){
        VirtualProtect(base+0x1056d53,5,cp,&unused);VirtualProtect(base+0x1c33a10,16,tp,&unused);log_append("BODYMAP: engine/drivetrain hook guard refused.\r\n");return;
    }
    for(unsigned k=0;k<2;++k){DWORD sp,hp;
        if(!VirtualProtect(base+sites[k],5,PAGE_EXECUTE_READWRITE,&sp)||!VirtualProtect(base+caves[k],16,PAGE_EXECUTE_READWRITE,&hp)){
            VirtualProtect(base+0x1056d53,5,cp,&unused);VirtualProtect(base+0x1c33a10,16,tp,&unused);return;
        }
        unsigned char ec[5]={0xe8,0,0,0,0};int32_t rel=(int32_t)(caves[k]-(sites[k]+5));memory_copy(ec+1,&rel,4);
        memory_copy(base+caves[k],jump,sizeof(jump));memory_copy(base+sites[k],ec,5);
        FlushInstructionCache(GetCurrentProcess(),base+caves[k],16);FlushInstructionCache(GetCurrentProcess(),base+sites[k],5);
        VirtualProtect(base+caves[k],16,hp,&unused);VirtualProtect(base+sites[k],5,sp,&unused);
    }
    body_map_count=header[1];memory_copy(base+0x1c33a10,jump,sizeof(jump));memory_copy(base+0x1056d53,call,sizeof(call));
    FlushInstructionCache(GetCurrentProcess(),base+0x1c33a10,16);FlushInstructionCache(GetCurrentProcess(),base+0x1056d53,5);
    VirtualProtect(base+0x1056d53,5,cp,&unused);VirtualProtect(base+0x1c33a10,16,tp,&unused);
    log_append("BODYMAP: guarded selected-part remapper installed.\r\n");
}

void media_overrides_prepare_hook(unsigned char *game_image) {
    if (image != game_image) {
        InterlockedExchange(&mount_state, 0);
    }
    image = game_image;
    prepare_body_part_maps(game_image);
    original_resolve = (ResolveFile)(image + 0x11f49b0);
    allocate = (Allocate)(image + 0x3229c0);
    construct_volume = (ConstructVolume)(image + 0x11e05a0);
    // Preserve the native RTTI locator preceding the method table.
    memory_copy(folder_vtable, image + 0x2eab910, sizeof(folder_vtable));
    original_exists = (FileExists)folder_vtable[1 + 0xe8 / 8];
    folder_vtable[1 + 0xe8 / 8] = (void *)folder_file_exists;
    original_open = (NativeFolderOpen)folder_vtable[1 + 0x138 / 8];
    folder_vtable[1 + 0x138 / 8] = (void *)folder_open;
    uintptr_t original = (uintptr_t)original_resolve, callback = (uintptr_t)resolve_file;
    memory_copy(original_pointer, &original, sizeof(original));
    memory_copy(callback_pointer, &callback, sizeof(callback));
}

#ifdef FH2_TWEAKS_TEST
__declspec(dllexport) void *Fh2TestMediaOverridesHookAddress(void) {
    return (void *)resolve_file;
}

__declspec(dllexport) void Fh2TestMediaOverridesReset(void) {
    InterlockedExchange(&mount_state, 0);
}
#endif


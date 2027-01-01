// SPDX-License-Identifier: GPL-3.0-or-later
// bc250bench: our own load for the BC-250's GPU driver, a scene at a time. Win Game Benchmark starts it and reads
// what it prints. So far: the probe and six Direct3D 12 scenes.
//
//   bc250bench --probe                          what the driver says it can do, as one line "PROBE: key=value ..."
//   bc250bench --scene fill --seconds 20        one scene, as one line "BENCH: key=value ..."
//       --iterations 2048                       how heavy each pixel is: the BC-250's GPU is 98% busy with this many
//   bc250bench --scene draws --seconds 20       many small draws: what the driver costs the processor
//       --draws 20000                           how many in a frame
//   bc250bench --scene shapes --seconds 20      balls of many small triangles: how fast the GPU works through shapes
//       --triangles 150000000                   how many in a frame, rounded up to whole balls
//   bc250bench --scene textures --seconds 20    more textures than fit in the video memory
//       --megabytes 9600                        all textures together; a frame uses 4096 MB of them, and 64 MB are new
//   bc250bench --scene smoke --seconds 20       drifting smoke, worked out by compute shaders and drawn once
//       --steps 160                             how often a frame works out every point of the smoke
//   bc250bench --scene effects --seconds 20     a new effect in every frame: how long the driver takes to translate one
//       --effects 1500                          how many there are. The scene ends early when it has shown them all
//       --frames C:\path\frames.txt            every frame's time in ms, a line each, for the graph
//       --marker C:\path\running.txt            written and flushed before the scene, removed after it: a hang ends
//                                               in a bugcheck on this driver, and the file then names the scene
//
// Every scene draws off screen at 1920 x 1080 and waits for the GPU after each frame, so a frame's time is the GPU's
// own. The GPU's timestamps around the draws give the time without the driver's work on the CPU, and cpu_ms is that work:
// the time to record one frame's commands and hand them to the driver. move_ms is the time the driver takes in textures to
// make the next ones ready for use. It may leave them outside the video memory: the GPU reads them there too.
// make_ms is the time in effects to make the frame's new one. A driver can leave a part of that work, or all of it, until the
// commands that use the effect: then it is in cpu_ms.
// Exit codes: 0 done, 1 wrong arguments, 2 a call failed, 3 the GPU did not answer in 30 s or the device was removed.

#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <d3dcompiler.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <numeric>
#include <string>
#include <thread>
#include <vector>

static const int VERSION = 1;               // one higher when a scene changes: its older results no longer compare
static const UINT WIDTH = 1920, HEIGHT = 1080;
static const double WARM_UP = 2.0;          // s before the frames count: the clock rises and the shader is compiled
static const DWORD FRAME_WAIT = 30000;      // ms for one frame before the run gives up

template <class T> struct Com {             // releases what it holds; no WRL, so any Windows compiler builds this
    T* p = nullptr;
    Com() = default;
    Com(const Com&) = delete;
    Com& operator=(const Com&) = delete;
    ~Com() { if (p) p->Release(); }
    T** operator&() { return &p; }
    T* operator->() const { return p; }
    T* get() const { return p; }
};

static std::wstring running;                // the marker of the scene that runs

[[noreturn]] static void fail(int code, const char* what, HRESULT hr = S_OK) {
    if (!running.empty()) DeleteFileW(running.c_str());     // the board is still up
    printf("ERROR: %s (0x%08lX)\n", what, static_cast<unsigned long>(hr));
    fflush(stdout);
    ExitProcess(code);
}

static void check(HRESULT hr, const char* what) { if (FAILED(hr)) fail(2, what, hr); }

// *text* in the file *path*, on the disk at once: the marker is there also when the board stops a moment later
static void mark(const std::wstring& path, const std::string& text) {
    if (path.empty()) return;
    HANDLE file = CreateFileW(path.c_str(), GENERIC_WRITE, FILE_SHARE_READ, nullptr, CREATE_ALWAYS,
                              FILE_ATTRIBUTE_NORMAL | FILE_FLAG_WRITE_THROUGH, nullptr);
    if (file == INVALID_HANDLE_VALUE) return;
    DWORD written = 0;
    WriteFile(file, text.data(), static_cast<DWORD>(text.size()), &written, nullptr);
    FlushFileBuffers(file);
    CloseHandle(file);
}

static double now() {
    static LARGE_INTEGER rate = [] { LARGE_INTEGER r; QueryPerformanceFrequency(&r); return r; }();
    LARGE_INTEGER count;
    QueryPerformanceCounter(&count);
    return static_cast<double>(count.QuadPart) / static_cast<double>(rate.QuadPart);
}

struct Gpu {
    Com<IDXGIAdapter1> adapter;
    Com<ID3D12Device> device;
    DXGI_ADAPTER_DESC1 desc{};
};

// The first GPU that is no software one. The line names it, so the window can tell it is the BC-250's (1002:13FE).
static void open(Gpu& gpu) {
    Com<IDXGIFactory4> factory;
    check(CreateDXGIFactory2(0, IID_PPV_ARGS(&factory)), "CreateDXGIFactory2");
    for (UINT number = 0; ; number++) {
        Com<IDXGIAdapter1> adapter;
        if (factory->EnumAdapters1(number, &adapter) == DXGI_ERROR_NOT_FOUND) fail(2, "no GPU with Direct3D 12");
        DXGI_ADAPTER_DESC1 desc;
        adapter->GetDesc1(&desc);
        if (desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) continue;
        if (SUCCEEDED(D3D12CreateDevice(adapter.get(), D3D_FEATURE_LEVEL_11_0, IID_PPV_ARGS(&gpu.device)))) {
            gpu.adapter.p = adapter.p;
            adapter.p = nullptr;
            gpu.desc = desc;
            return;
        }
    }
}

static int level(D3D_FEATURE_LEVEL value) { return ((value >> 12) & 0xF) * 10 + ((value >> 8) & 0xF); }   // 12_1 as 121

// --- The probe: what the driver says it can do. Two builds' lines are compared, and a change is a finding. ---------

static int probe() {
    Gpu gpu;
    open(gpu);
    ID3D12Device* device = gpu.device.get();

    D3D_FEATURE_LEVEL asked[] = { D3D_FEATURE_LEVEL_12_2, D3D_FEATURE_LEVEL_12_1, D3D_FEATURE_LEVEL_12_0,
                                  D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0 };
    D3D12_FEATURE_DATA_FEATURE_LEVELS levels = { static_cast<UINT>(std::size(asked)), asked, D3D_FEATURE_LEVEL_11_0 };
    check(device->CheckFeatureSupport(D3D12_FEATURE_FEATURE_LEVELS, &levels, sizeof(levels)), "could not read the feature levels");

    D3D12_FEATURE_DATA_D3D12_OPTIONS options{};
    D3D12_FEATURE_DATA_D3D12_OPTIONS5 options5{};
    D3D12_FEATURE_DATA_D3D12_OPTIONS7 options7{};
    device->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS, &options, sizeof(options));
    device->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS5, &options5, sizeof(options5));    // 0 when not known
    device->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS7, &options7, sizeof(options7));

    // The highest shader model: the call fails for a model the runtime does not know, so the next lower one is asked
    int shader_model = 0;
    for (D3D_SHADER_MODEL model : { D3D_SHADER_MODEL_6_6, D3D_SHADER_MODEL_6_5, D3D_SHADER_MODEL_6_4, D3D_SHADER_MODEL_6_3,
                                    D3D_SHADER_MODEL_6_2, D3D_SHADER_MODEL_6_1, D3D_SHADER_MODEL_6_0, D3D_SHADER_MODEL_5_1 }) {
        D3D12_FEATURE_DATA_SHADER_MODEL data = { model };
        if (SUCCEEDED(device->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL, &data, sizeof(data)))) {
            shader_model = (data.HighestShaderModel >> 4) * 10 + (data.HighestShaderModel & 0xF);  // 6.6 as 66
            break;
        }
    }

    unsigned long long budget = 0;
    Com<IDXGIAdapter3> adapter3;
    if (SUCCEEDED(gpu.adapter->QueryInterface(IID_PPV_ARGS(&adapter3)))) {
        DXGI_QUERY_VIDEO_MEMORY_INFO memory{};
        if (SUCCEEDED(adapter3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &memory))) budget = memory.Budget >> 20;
    }

    printf("PROBE: api=d3d12 vendor=%04X device=%04X feature_level=%d shader_model=%d raytracing_tier=%d "
           "mesh_shader_tier=%d conservative_raster_tier=%d rovs=%d tiled_resources_tier=%d resource_binding_tier=%d "
           "dedicated_mb=%llu shared_mb=%llu budget_mb=%llu\n",
           gpu.desc.VendorId, gpu.desc.DeviceId, level(levels.MaxSupportedFeatureLevel), shader_model,
           static_cast<int>(options5.RaytracingTier), static_cast<int>(options7.MeshShaderTier),
           static_cast<int>(options.ConservativeRasterizationTier), options.ROVsSupported ? 1 : 0,
           static_cast<int>(options.TiledResourcesTier), static_cast<int>(options.ResourceBindingTier),
           static_cast<unsigned long long>(gpu.desc.DedicatedVideoMemory >> 20),
           static_cast<unsigned long long>(gpu.desc.SharedSystemMemory >> 20), budget);
    return 0;
}

// --- The scene "fill": one triangle over the whole picture, and a pixel shader that works *iterations* times -----

static const char FILL[] = R"(
cbuffer Scene : register(b0) { uint iterations; float time; };
float4 VS(uint id : SV_VertexID) : SV_Position {
    float2 corner = float2((id << 1) & 2, id & 2);
    return float4(corner * float2(2, -2) + float2(-1, 1), 0, 1);
}
float4 PS(float4 at : SV_Position) : SV_Target {
    float2 uv = at.xy / float2(1920, 1080);
    float3 color = 0;
    for (uint i = 0; i < iterations; i++) {
        float f = i * 0.37 + time;
        color += 0.5 + 0.5 * sin(float3(uv.x * 13 + f, uv.y * 17 - f, (uv.x + uv.y) * 7 + f));
    }
    return float4(color / max(iterations, 1u), 1);
}
)";

// --- The scene "draws": thousands of small triangles, each a draw of its own with its own numbers, as a game's objects --

static const char DRAWS[] = R"(
cbuffer Place : register(b0) { float2 at; float2 size; };
cbuffer Object : register(b1) { float4 color; };
float4 VS(uint id : SV_VertexID) : SV_Position {
    float2 corner = float2(id == 1, id == 2);
    return float4(at + corner * size, 0, 1);
}
float4 PS(float4 place : SV_Position) : SV_Target { return color; }
float4 PS2(float4 place : SV_Position) : SV_Target { return color.bgra; }
)";
static const UINT OBJECT = 256;             // bytes of one draw's own numbers: the step Direct3D 12 asks for
static const UINT SWITCH = 32;              // draws after which the other pipeline comes, as a game's next material

// --- The scene "shapes": rows of turning balls, each made of 262,144 triangles, that lie partly behind each other -------

static const char SHAPES[] = R"(
cbuffer Scene : register(b0) { float time; uint columns; uint rows; };
struct Point { float4 place : SV_Position; float light : LIGHT; };
Point VS(float3 at : POSITION, float3 normal : NORMAL, uint ball : SV_InstanceID) {
    float s, c;
    sincos(time + ball, s, c);
    at = float3(at.x * c - at.z * s, at.y, at.x * s + at.z * c);
    normal = float3(normal.x * c - normal.z * s, normal.y, normal.x * s + normal.z * c);
    float2 cell = float2(2.0 / columns, 2.0 / rows);
    float2 middle = float2(-1, 1) + cell * float2(ball % columns + 0.5, -(ball / columns + 0.5));
    float radius = 0.7 * min(cell.x * 16.0 / 9.0, cell.y);
    Point result;
    result.place = float4(middle + at.xy * float2(9.0 / 16.0, 1) * radius, 0.5 + at.z * 0.3 + (ball % 7) * 0.02, 1);
    result.light = 0.15 + 0.85 * saturate(dot(normal, normalize(float3(-1, 1, -1))));
    return result;
}
float4 PS(Point input) : SV_Target { return float4(input.light * float3(1, 0.8, 0.5), 1); }
)";
static const UINT AROUND = 512, DOWN = 256;             // squares of a ball, two triangles each
static const UINT BALL = AROUND * DOWN * 2;             // triangles of a ball

struct Corner { float at[3], normal[3]; };

static void ball(std::vector<Corner>& corners, std::vector<UINT>& order) {
    const double pi = 3.14159265358979323846;
    for (UINT down = 0; down <= DOWN; down++) {
        for (UINT around = 0; around <= AROUND; around++) {
            const double turn = 2 * pi * around / AROUND, fall = pi * down / DOWN;
            const float x = static_cast<float>(std::sin(fall) * std::cos(turn)), y = static_cast<float>(std::cos(fall)),
                        z = static_cast<float>(std::sin(fall) * std::sin(turn));
            corners.push_back({ { x, y, z }, { x, y, z } });
        }
    }
    for (UINT down = 0; down < DOWN; down++) {
        for (UINT around = 0; around < AROUND; around++) {
            const UINT a = down * (AROUND + 1) + around, b = a + 1, c = a + AROUND + 1, d = c + 1;
            for (UINT corner : { a, b, c, b, d, c }) order.push_back(corner);       // clockwise from outside
        }
    }
}

// --- The scene "textures": a picture of tiles, each with a texture of its own. Every frame the oldest textures may leave
// the video memory and as many others are needed, as in a game whose world is larger than that memory ------------------

static const char TEXTURES[] = R"(
cbuffer Scene : register(b0) { uint first; uint total; };
Texture2D<float4> textures[1024] : register(t0);
SamplerState smooth_sampler : register(s0);
struct Point { float4 place : SV_Position; float2 uv : UV; nointerpolation uint number : NUMBER; };
Point VS(uint id : SV_VertexID, uint tile : SV_InstanceID) {
    float2 corner = float2(id == 1 || id == 2 || id == 4, id == 2 || id == 4 || id == 5);
    Point result;
    result.place = float4(float2(-1, 1) + (float2(tile % 16, tile / 16) + corner) * float2(0.125, -0.125), 0, 1);
    result.uv = corner;
    result.number = (first + tile) % total;
    return result;
}
float4 PS(Point input) : SV_Target {
    float4 color = 0;
    for (uint i = 0; i < 16; i++)
        color += textures[NonUniformResourceIndex(input.number)]
            .SampleLevel(smooth_sampler, input.uv + float2(i * 0.137, i * 0.271), 0);
    return color / 16;
}
)";
static const UINT SIDE = 2048, TEXTURE_MB = 16;         // a texture's width and height, and its size: four bytes a pixel
static const UINT MOST = 1024;                          // as many as the shader has room for
static const UINT USED = 256, NEW = 4;                  // textures of a frame, and how many of them the last one did not use
static const UINT TINTS = 7;
static const UINT64 SPARE_MB = 1536;                    // memory that has to stay free for Windows

// The textures that do not fit go to the board's own memory. Too little of it would bring Windows to a stop
static void room_for(IDXGIAdapter1* adapter, UINT megabytes) {
    Com<IDXGIAdapter3> adapter3;
    DXGI_QUERY_VIDEO_MEMORY_INFO video{};
    check(adapter->QueryInterface(IID_PPV_ARGS(&adapter3)), "IDXGIAdapter3");
    check(adapter3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &video), "QueryVideoMemoryInfo");
    MEMORYSTATUSEX memory{};
    memory.dwLength = sizeof(memory);
    if (!GlobalMemoryStatusEx(&memory)) fail(2, "could not read the free memory");
    const UINT64 fits = video.Budget >> 20, outside = megabytes > fits ? megabytes - fits : 0;
    // Not ullAvailPageFile: a page file that Windows manages grows by itself, and that number does not count the growth
    if ((memory.ullAvailPhys >> 20) < outside + SPARE_MB)
        fail(2, "too little free memory for the textures. Close other programs");
}

// --- The scene "smoke": every step works out the speed, the pressure and the smoke of each point from the points around it,
// and the next step needs its result, so the driver must let the GPU wait in between -------------------------------------

static const char SMOKE[] = R"(
cbuffer Scene : register(b0) { float time; uint start; };
Texture2D<float4> last : register(t0);              // of each point: the speed (x and y), the smoke and the pressure
RWTexture2D<float4> next : register(u0);
SamplerState smooth_sampler : register(s0);
static const int2 SIZE = int2(1920, 1080);
float4 near(int2 at) { return last.Load(int3(clamp(at, 0, SIZE - 1), 0)); }
[numthreads(8, 8, 1)]
void CS(uint3 id : SV_DispatchThreadID) {
    int2 at = id.xy;
    if (start) { next[at] = float4(0, 0, 0, 1); return; }
    float4 here = near(at), left = near(at - int2(1, 0)), right = near(at + int2(1, 0)),
           up = near(at - int2(0, 1)), down = near(at + int2(0, 1));
    float4 across = (right - left) * 0.5, along = (down - up) * 0.5;
    float4 value = last.SampleLevel(smooth_sampler, (at + 0.5 - here.xy) / SIZE, 0);        // what drifted to this point
    value.xy += 0.1 * (left + right + up + down - 4 * here).xy - 0.2 * float2(across.w, along.w);
    value.w -= 0.5 * (across.x + along.y);
    for (uint n = 0; n < 6; n++) {                  // six fans that swing, and blow smoke
        float2 fan = float2(1920 * (n + 0.5) / 6, 900 + 60 * sin(time * 0.7 + n));
        float force = exp(-dot(at - fan, at - fan) / 900);
        value.xy += force * 0.35 * float2(sin(time * 1.3 + n * 2), -1);
        value.z += force * 0.08;
    }
    value.z *= 0.9995;
    next[at] = clamp(value, float4(-8, -8, 0, 0.5), float4(8, 8, 1, 2));
}
float4 VS(uint id : SV_VertexID) : SV_Position {
    float2 corner = float2((id << 1) & 2, id & 2);
    return float4(corner * float2(2, -2) + float2(-1, 1), 0, 1);
}
float4 PS(float4 at : SV_Position) : SV_Target {
    float4 value = last.Load(int3(at.xy, 0));
    return float4(value.z * float3(1, 0.85, 0.7) + 0.05 * abs(value.xyx), 1);
}
)";

// --- The scene "effects": a wall of 64 tiles. Every frame one of them gets an effect the driver has not seen, as in a game
// that enters a new area. The effects differ in their numbers and in their code, and every run has the same ones ---------

static const char EFFECTS[] = R"(
cbuffer Place : register(b0) { float2 at; float2 size; };
struct Point { float4 place : SV_Position; float2 uv : UV; };
static const float A = frac(NUMBER * 0.618034), B = frac(NUMBER * 0.414214), C = frac(NUMBER * 0.732051);
Point VS(uint id : SV_VertexID) {
    float2 corner = float2(id == 1 || id == 2 || id == 4, id == 2 || id == 4 || id == 5);
    Point result;
    result.place = float4(at + corner * size, 0, 1);
    result.uv = corner;
    return result;
}
float random(float2 at) { return frac(sin(dot(at, float2(12.9898 + A, 78.233 + B))) * 43758.5453); }
float noise(float2 at) {
    float2 cell = floor(at), part = frac(at);
    part = part * part * (3 - 2 * part);
    return lerp(lerp(random(cell), random(cell + float2(1, 0)), part.x),
                lerp(random(cell + float2(0, 1)), random(cell + 1), part.x), part.y);
}
float cloud(float2 at) {
    float value = 0, part = 0.5;
#if NUMBER & 1
    [unroll]
#else
    [loop]
#endif
    for (int n = 0; n < 5; n++) { value += part * noise(at); at = at * (2 + 0.1 * C) + A; part *= 0.5; }
    return value;
}
float4 PS(Point input) : SV_Target {
    float2 uv = input.uv * (3 + 4 * B);
#if NUMBER & 2
    uv += cloud(uv + C) * 2;
#endif
    float height = cloud(uv);
    float3 normal = normalize(float3(height - cloud(uv + float2(0.02, 0)), height - cloud(uv + float2(0, 0.02)), 0.03));
    float3 color = 0, base = lerp(float3(A, B, C), float3(C, A, B), height);
    for (int n = 0; n < 2 + (NUMBER >> 2) % 4; n++) {
        float3 light = normalize(float3(sin(n * 2.4 + A * 6), cos(n * 2.4 + B * 6), 1));
        float gloss = pow(saturate(dot(normal, normalize(light + float3(0, 0, 1)))), 8 + 56 * C);
        if (dot(normal, light) > 0) color += base * dot(normal, light) + gloss * 0.4;
    }
    return float4(color / (1 + color), 1);
}
)";
static const UINT SHOWN = 64, ACROSS = 8;               // tiles of the wall, and of one row

static void compile(const char* source, const char* entry, const char* target, ID3DBlob** code) {
    Com<ID3DBlob> errors;
    HRESULT hr = D3DCompile(source, strlen(source), "scene", nullptr, nullptr, entry, target,
                            D3DCOMPILE_OPTIMIZATION_LEVEL3, 0, code, &errors);
    if (FAILED(hr)) {
        if (errors.get()) printf("%s\n", static_cast<const char*>(errors->GetBufferPointer()));
        fail(2, "could not compile the shader", hr);
    }
}

static D3D12_HEAP_PROPERTIES heap(D3D12_HEAP_TYPE type) {
    D3D12_HEAP_PROPERTIES properties{};
    properties.Type = type;
    return properties;
}

// No kept effects, for this program only
static void no_cache(ID3D12Device* device) {
    Com<ID3D12Device9> device9;
    HRESULT hr = device->QueryInterface(IID_PPV_ARGS(&device9));
    if (SUCCEEDED(hr))
        hr = device9->ShaderCacheControl(D3D12_SHADER_CACHE_KIND_FLAG_IMPLICIT_D3D_CACHE_FOR_DRIVER |
                                         D3D12_SHADER_CACHE_KIND_FLAG_IMPLICIT_D3D_CONVERSIONS |
                                         D3D12_SHADER_CACHE_KIND_FLAG_IMPLICIT_DRIVER_MANAGED,
                                         D3D12_SHADER_CACHE_CONTROL_FLAG_DISABLE);
    printf("CACHE: off=%d answer=0x%08lx\n", SUCCEEDED(hr) ? 1 : 0, static_cast<unsigned long>(hr));
}

static void effect(UINT number, const char* entry, const char* target, ID3DBlob** code) {
    compile(("#define NUMBER " + std::to_string(number) + "\n" + EFFECTS).c_str(), entry, target, code);
}

// one of them: the scene, and how heavy it is
struct Load { UINT iterations = 0, draws = 0, triangles = 0, megabytes = 0, steps = 0, effects = 0; };

static int run(double seconds, const Load& load, const std::wstring& marker, const std::wstring& frames) {
    const UINT iterations = load.iterations, draws = load.draws, steps = load.steps, effects = load.effects;
    const UINT balls = (load.triangles + BALL - 1) / BALL, triangles = balls * BALL;
    const UINT total = load.megabytes / TEXTURE_MB, megabytes = total * TEXTURE_MB;       // textures
    const char* const source = draws ? DRAWS : triangles ? SHAPES : total ? TEXTURES : steps ? SMOKE : FILL;
    const char* const name = draws ? "draws" : triangles ? "shapes" : total ? "textures" : steps ? "smoke" :
                             effects ? "effects" : "fill";
    if (effects) {
        // The driver keeps what it translated on the SSD. Without this, only the first run would have new effects. These two
        // are the BC-250 driver's own switches, and Windows' switch follows once there is a device
        _putenv_s("MESA_SHADER_CACHE_DISABLE", "true");
        _putenv_s("VKD3D_SHADER_CACHE", "0");
    }
    Gpu gpu;
    open(gpu);
    ID3D12Device* device = gpu.device.get();
    if (total) room_for(gpu.adapter.get(), megabytes);
    if (effects) no_cache(device);
    running = marker;
    mark(marker, std::string("scene=") + name + " api=d3d12\r\n");

    D3D12_COMMAND_QUEUE_DESC queue_desc{};
    queue_desc.Type = D3D12_COMMAND_LIST_TYPE_DIRECT;
    Com<ID3D12CommandQueue> queue;
    Com<ID3D12CommandAllocator> allocator;
    Com<ID3D12GraphicsCommandList> list;
    Com<ID3D12Fence> fence;
    check(device->CreateCommandQueue(&queue_desc, IID_PPV_ARGS(&queue)), "CreateCommandQueue");
    check(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT, IID_PPV_ARGS(&allocator)), "CreateCommandAllocator");
    check(device->CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, allocator.get(), nullptr, IID_PPV_ARGS(&list)),
          "CreateCommandList");
    check(list->Close(), "Close");
    check(device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&fence)), "CreateFence");
    HANDLE done = CreateEventW(nullptr, FALSE, FALSE, nullptr);

    // The picture it draws into, never shown
    D3D12_RESOURCE_DESC picture_desc{};
    picture_desc.Dimension = D3D12_RESOURCE_DIMENSION_TEXTURE2D;
    picture_desc.Width = WIDTH;
    picture_desc.Height = HEIGHT;
    picture_desc.DepthOrArraySize = 1;
    picture_desc.MipLevels = 1;
    picture_desc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    picture_desc.SampleDesc.Count = 1;
    picture_desc.Flags = D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET;
    D3D12_CLEAR_VALUE clear{};
    clear.Format = picture_desc.Format;
    clear.Color[3] = 1.0f;
    D3D12_HEAP_PROPERTIES on_gpu = heap(D3D12_HEAP_TYPE_DEFAULT);
    Com<ID3D12Resource> picture;
    check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &picture_desc, D3D12_RESOURCE_STATE_RENDER_TARGET,
                                          &clear, IID_PPV_ARGS(&picture)), "could not create the picture");
    D3D12_DESCRIPTOR_HEAP_DESC views_desc{};
    views_desc.Type = D3D12_DESCRIPTOR_HEAP_TYPE_RTV;
    views_desc.NumDescriptors = 1;
    Com<ID3D12DescriptorHeap> views;
    check(device->CreateDescriptorHeap(&views_desc, IID_PPV_ARGS(&views)), "CreateDescriptorHeap");
    D3D12_CPU_DESCRIPTOR_HANDLE view = views->GetCPUDescriptorHandleForHeapStart();
    device->CreateRenderTargetView(picture.get(), nullptr, view);

    // The GPU's clock before and after the draw, and the 16 bytes the two times are copied to
    D3D12_QUERY_HEAP_DESC times_desc{};
    times_desc.Type = D3D12_QUERY_HEAP_TYPE_TIMESTAMP;
    times_desc.Count = 2;
    Com<ID3D12QueryHeap> times;
    check(device->CreateQueryHeap(&times_desc, IID_PPV_ARGS(&times)), "CreateQueryHeap");
    D3D12_RESOURCE_DESC read_desc{};
    read_desc.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER;
    read_desc.Width = 2 * sizeof(UINT64);
    read_desc.Height = 1;
    read_desc.DepthOrArraySize = 1;
    read_desc.MipLevels = 1;
    read_desc.SampleDesc.Count = 1;
    read_desc.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
    D3D12_HEAP_PROPERTIES readable = heap(D3D12_HEAP_TYPE_READBACK);
    Com<ID3D12Resource> read;
    check(device->CreateCommittedResource(&readable, D3D12_HEAP_FLAG_NONE, &read_desc, D3D12_RESOURCE_STATE_COPY_DEST,
                                          nullptr, IID_PPV_ARGS(&read)), "could not create the buffer for the times");
    UINT64 ticks = 0;
    check(queue->GetTimestampFrequency(&ticks), "GetTimestampFrequency");

    // The shader's numbers. fill: iterations and time. draws: a place and a size, and the draw's own part of a buffer
    Com<ID3DBlob> vertex, pixel, pixel2, signature_code, signature_errors;
    if (effects) {
        effect(0, "VS", "vs_5_0", &vertex);
        effect(0, "PS", "ps_5_0", &pixel);
    } else {
        compile(source, "VS", total ? "vs_5_1" : "vs_5_0", &vertex);
        compile(source, "PS", total ? "ps_5_1" : "ps_5_0", &pixel);
    }
    if (draws) compile(source, "PS2", "ps_5_0", &pixel2);
    D3D12_ROOT_PARAMETER numbers[2]{};
    numbers[0].ParameterType = D3D12_ROOT_PARAMETER_TYPE_32BIT_CONSTANTS;
    numbers[0].Constants.ShaderRegister = 0;
    numbers[0].Constants.Num32BitValues = draws || effects ? 4 : triangles ? 3 : 2;
    numbers[0].ShaderVisibility = draws || triangles || effects ? D3D12_SHADER_VISIBILITY_VERTEX : D3D12_SHADER_VISIBILITY_PIXEL;
    numbers[1].ParameterType = D3D12_ROOT_PARAMETER_TYPE_CBV;
    numbers[1].Descriptor.ShaderRegister = 1;
    numbers[1].ShaderVisibility = D3D12_SHADER_VISIBILITY_PIXEL;
    D3D12_DESCRIPTOR_RANGE range[2]{};
    range[0].RangeType = D3D12_DESCRIPTOR_RANGE_TYPE_SRV;
    range[0].NumDescriptors = total ? MOST : 1;
    range[1].RangeType = D3D12_DESCRIPTOR_RANGE_TYPE_UAV;
    range[1].NumDescriptors = 1;
    range[1].OffsetInDescriptorsFromTableStart = 1;
    D3D12_STATIC_SAMPLER_DESC sampler{};
    sampler.Filter = D3D12_FILTER_MIN_MAG_MIP_LINEAR;
    sampler.AddressU = sampler.AddressV = sampler.AddressW =
        steps ? D3D12_TEXTURE_ADDRESS_MODE_CLAMP : D3D12_TEXTURE_ADDRESS_MODE_WRAP;
    sampler.MaxLOD = D3D12_FLOAT32_MAX;
    sampler.ShaderVisibility = steps ? D3D12_SHADER_VISIBILITY_ALL : D3D12_SHADER_VISIBILITY_PIXEL;
    if (total || steps) {
        numbers[0].ShaderVisibility = steps ? D3D12_SHADER_VISIBILITY_ALL : D3D12_SHADER_VISIBILITY_VERTEX;
        numbers[1].ParameterType = D3D12_ROOT_PARAMETER_TYPE_DESCRIPTOR_TABLE;
        numbers[1].DescriptorTable = { steps ? 2u : 1u, range };
        if (steps) numbers[1].ShaderVisibility = D3D12_SHADER_VISIBILITY_ALL;
    }
    D3D12_ROOT_SIGNATURE_DESC signature_desc{};
    signature_desc.NumStaticSamplers = total || steps ? 1 : 0;
    signature_desc.pStaticSamplers = &sampler;
    signature_desc.NumParameters = draws || total || steps ? 2 : 1;
    signature_desc.pParameters = numbers;
    if (triangles) signature_desc.Flags = D3D12_ROOT_SIGNATURE_FLAG_ALLOW_INPUT_ASSEMBLER_INPUT_LAYOUT;
    check(D3D12SerializeRootSignature(&signature_desc, D3D_ROOT_SIGNATURE_VERSION_1, &signature_code, &signature_errors),
          "D3D12SerializeRootSignature");
    Com<ID3D12RootSignature> signature;
    check(device->CreateRootSignature(0, signature_code->GetBufferPointer(), signature_code->GetBufferSize(),
                                      IID_PPV_ARGS(&signature)), "CreateRootSignature");

    D3D12_GRAPHICS_PIPELINE_STATE_DESC pipeline_desc{};
    pipeline_desc.pRootSignature = signature.get();
    pipeline_desc.VS = { vertex->GetBufferPointer(), vertex->GetBufferSize() };
    pipeline_desc.PS = { pixel->GetBufferPointer(), pixel->GetBufferSize() };
    pipeline_desc.BlendState.RenderTarget[0].RenderTargetWriteMask = D3D12_COLOR_WRITE_ENABLE_ALL;
    pipeline_desc.SampleMask = UINT_MAX;
    pipeline_desc.RasterizerState.FillMode = D3D12_FILL_MODE_SOLID;
    pipeline_desc.RasterizerState.CullMode = D3D12_CULL_MODE_NONE;
    pipeline_desc.RasterizerState.DepthClipEnable = TRUE;
    pipeline_desc.PrimitiveTopologyType = D3D12_PRIMITIVE_TOPOLOGY_TYPE_TRIANGLE;
    pipeline_desc.NumRenderTargets = 1;
    pipeline_desc.RTVFormats[0] = picture_desc.Format;
    pipeline_desc.SampleDesc.Count = 1;
    const D3D12_INPUT_ELEMENT_DESC corner_desc[] = {
        { "POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, 0, D3D12_INPUT_CLASSIFICATION_PER_VERTEX_DATA, 0 },
        { "NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, 12, D3D12_INPUT_CLASSIFICATION_PER_VERTEX_DATA, 0 } };
    if (triangles) {                        // the near side of a ball hides what is behind it
        pipeline_desc.InputLayout = { corner_desc, static_cast<UINT>(std::size(corner_desc)) };
        pipeline_desc.RasterizerState.CullMode = D3D12_CULL_MODE_BACK;
        pipeline_desc.DepthStencilState.DepthEnable = TRUE;
        pipeline_desc.DepthStencilState.DepthWriteMask = D3D12_DEPTH_WRITE_MASK_ALL;
        pipeline_desc.DepthStencilState.DepthFunc = D3D12_COMPARISON_FUNC_LESS;
        pipeline_desc.DSVFormat = DXGI_FORMAT_D32_FLOAT;
    }
    Com<ID3D12PipelineState> pipeline;
    double before = now();
    check(device->CreateGraphicsPipelineState(&pipeline_desc, IID_PPV_ARGS(&pipeline)), "CreateGraphicsPipelineState");
    double pipeline_ms = (now() - before) * 1000;

    // draws: the second pipeline, and the buffer the processor writes each draw's numbers in, every frame anew
    Com<ID3D12PipelineState> pipeline2;
    Com<ID3D12Resource> objects;
    char* object = nullptr;
    if (draws) {
        pipeline_desc.PS = { pixel2->GetBufferPointer(), pixel2->GetBufferSize() };
        before = now();
        check(device->CreateGraphicsPipelineState(&pipeline_desc, IID_PPV_ARGS(&pipeline2)), "CreateGraphicsPipelineState");
        pipeline_ms += (now() - before) * 1000;
        D3D12_RESOURCE_DESC objects_desc = read_desc;
        objects_desc.Width = static_cast<UINT64>(draws) * OBJECT;
        D3D12_HEAP_PROPERTIES writable = heap(D3D12_HEAP_TYPE_UPLOAD);
        check(device->CreateCommittedResource(&writable, D3D12_HEAP_FLAG_NONE, &objects_desc, D3D12_RESOURCE_STATE_GENERIC_READ,
                                              nullptr, IID_PPV_ARGS(&objects)), "could not create the buffer for the draws");
        D3D12_RANGE none = { 0, 0 };
        check(objects->Map(0, &none, reinterpret_cast<void**>(&object)), "Map");
    }
    // shapes: the ball in the GPU's own memory, copied there once, and the depth of the picture
    Com<ID3D12Resource> corners, order, depth;
    Com<ID3D12DescriptorHeap> depths;
    D3D12_CPU_DESCRIPTOR_HANDLE depth_view{};
    D3D12_VERTEX_BUFFER_VIEW corners_view{};
    D3D12_INDEX_BUFFER_VIEW order_view{};
    if (triangles) {
        std::vector<Corner> corner_list;
        std::vector<UINT> order_list;
        ball(corner_list, order_list);
        const UINT64 corner_size = corner_list.size() * sizeof(Corner), order_size = order_list.size() * sizeof(UINT);
        D3D12_RESOURCE_DESC buffer_desc = read_desc;
        D3D12_HEAP_PROPERTIES writable = heap(D3D12_HEAP_TYPE_UPLOAD);
        Com<ID3D12Resource> upload;
        buffer_desc.Width = corner_size + order_size;
        check(device->CreateCommittedResource(&writable, D3D12_HEAP_FLAG_NONE, &buffer_desc, D3D12_RESOURCE_STATE_GENERIC_READ,
                                              nullptr, IID_PPV_ARGS(&upload)), "could not create the upload for the ball");
        char* bytes = nullptr;
        D3D12_RANGE none = { 0, 0 };
        check(upload->Map(0, &none, reinterpret_cast<void**>(&bytes)), "Map");
        memcpy(bytes, corner_list.data(), static_cast<size_t>(corner_size));
        memcpy(bytes + corner_size, order_list.data(), static_cast<size_t>(order_size));
        upload->Unmap(0, nullptr);
        buffer_desc.Width = corner_size;
        check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &buffer_desc, D3D12_RESOURCE_STATE_COMMON,
                                              nullptr, IID_PPV_ARGS(&corners)), "could not create the corners of the ball");
        buffer_desc.Width = order_size;
        check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &buffer_desc, D3D12_RESOURCE_STATE_COMMON,
                                              nullptr, IID_PPV_ARGS(&order)), "could not create the triangles of the ball");
        check(allocator->Reset(), "allocator Reset");
        check(list->Reset(allocator.get(), nullptr), "list Reset");
        list->CopyBufferRegion(corners.get(), 0, upload.get(), 0, corner_size);
        list->CopyBufferRegion(order.get(), 0, upload.get(), corner_size, order_size);
        check(list->Close(), "list Close");
        ID3D12CommandList* lists[] = { list.get() };
        queue->ExecuteCommandLists(1, lists);
        Com<ID3D12Fence> copied;
        check(device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&copied)), "CreateFence");
        check(queue->Signal(copied.get(), 1), "Signal");
        check(copied->SetEventOnCompletion(1, done), "SetEventOnCompletion");
        if (WaitForSingleObject(done, FRAME_WAIT) != WAIT_OBJECT_0) fail(3, "the GPU did not answer in 30 seconds");
        corners_view = { corners->GetGPUVirtualAddress(), static_cast<UINT>(corner_size), sizeof(Corner) };
        order_view = { order->GetGPUVirtualAddress(), static_cast<UINT>(order_size), DXGI_FORMAT_R32_UINT };

        D3D12_RESOURCE_DESC depth_desc = picture_desc;
        depth_desc.Format = DXGI_FORMAT_D32_FLOAT;
        depth_desc.Flags = D3D12_RESOURCE_FLAG_ALLOW_DEPTH_STENCIL;
        D3D12_CLEAR_VALUE far_away{};
        far_away.Format = depth_desc.Format;
        far_away.DepthStencil.Depth = 1.0f;
        check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &depth_desc, D3D12_RESOURCE_STATE_DEPTH_WRITE,
                                              &far_away, IID_PPV_ARGS(&depth)), "could not create the depth");
        views_desc.Type = D3D12_DESCRIPTOR_HEAP_TYPE_DSV;
        check(device->CreateDescriptorHeap(&views_desc, IID_PPV_ARGS(&depths)), "CreateDescriptorHeap");
        depth_view = depths->GetCPUDescriptorHandleForHeapStart();
        device->CreateDepthStencilView(depth.get(), nullptr, depth_view);
    }
    // textures: all of them, filled with noise in seven tints. Those the first frame does not use may leave the memory
    std::vector<ID3D12Pageable*> textures;
    Com<ID3D12DescriptorHeap> list_of_textures;
    if (total) {
        D3D12_DESCRIPTOR_HEAP_DESC shown_desc{};
        shown_desc.Type = D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;
        shown_desc.NumDescriptors = MOST;
        shown_desc.Flags = D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
        check(device->CreateDescriptorHeap(&shown_desc, IID_PPV_ARGS(&list_of_textures)), "CreateDescriptorHeap");
        D3D12_RESOURCE_DESC buffer_desc = read_desc;
        const UINT64 bytes_each = static_cast<UINT64>(TEXTURE_MB) << 20;
        buffer_desc.Width = TINTS * bytes_each;
        D3D12_HEAP_PROPERTIES writable = heap(D3D12_HEAP_TYPE_UPLOAD);
        Com<ID3D12Resource> upload;
        check(device->CreateCommittedResource(&writable, D3D12_HEAP_FLAG_NONE, &buffer_desc, D3D12_RESOURCE_STATE_GENERIC_READ,
                                              nullptr, IID_PPV_ARGS(&upload)), "could not create the upload for the textures");
        UINT* pixels = nullptr;
        D3D12_RANGE none = { 0, 0 };
        check(upload->Map(0, &none, reinterpret_cast<void**>(&pixels)), "Map");
        UINT noise = 1;
        for (UINT tint = 0; tint < TINTS; tint++) {
            const UINT mask = 0xFF000000u | ((tint + 1) & 1 ? 0xFFu : 0x3Fu) | ((tint + 1) & 2 ? 0xFF00u : 0x3F00u) |
                              ((tint + 1) & 4 ? 0xFF0000u : 0x3F0000u);
            for (UINT n = 0; n < SIDE * SIDE; n++) {
                noise ^= noise << 13; noise ^= noise >> 17; noise ^= noise << 5;        // xorshift: noise does not compress
                *pixels++ = (noise & mask) | 0xFF000000u;
            }
        }
        upload->Unmap(0, nullptr);
        D3D12_RESOURCE_DESC texture_desc = picture_desc;
        texture_desc.Width = texture_desc.Height = SIDE;
        texture_desc.Flags = D3D12_RESOURCE_FLAG_NONE;
        const UINT step = device->GetDescriptorHandleIncrementSize(D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV);
        Com<ID3D12Fence> copied;
        check(device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&copied)), "CreateFence");
        for (UINT n = 0; n < total; n++) {
            ID3D12Resource* texture = nullptr;
            check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &texture_desc, D3D12_RESOURCE_STATE_COPY_DEST,
                                                  nullptr, IID_PPV_ARGS(&texture)), "could not create a texture");
            textures.push_back(texture);
            D3D12_CPU_DESCRIPTOR_HANDLE place = list_of_textures->GetCPUDescriptorHandleForHeapStart();
            place.ptr += static_cast<SIZE_T>(n) * step;
            device->CreateShaderResourceView(texture, nullptr, place);
            D3D12_TEXTURE_COPY_LOCATION to{}, from{};
            to.pResource = texture;
            to.Type = D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
            from.pResource = upload.get();
            from.Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;
            from.PlacedFootprint.Offset = n % TINTS * bytes_each;
            from.PlacedFootprint.Footprint = { picture_desc.Format, SIDE, SIDE, 1, SIDE * 4 };
            D3D12_RESOURCE_BARRIER ready{};
            ready.Transition = { texture, 0, D3D12_RESOURCE_STATE_COPY_DEST, D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE };
            check(allocator->Reset(), "allocator Reset");
            check(list->Reset(allocator.get(), nullptr), "list Reset");
            list->CopyTextureRegion(&to, 0, 0, 0, &from, nullptr);
            list->ResourceBarrier(1, &ready);
            check(list->Close(), "list Close");
            ID3D12CommandList* lists[] = { list.get() };
            queue->ExecuteCommandLists(1, lists);
            check(queue->Signal(copied.get(), n + 1), "Signal");
            check(copied->SetEventOnCompletion(n + 1, done), "SetEventOnCompletion");
            if (WaitForSingleObject(done, FRAME_WAIT) != WAIT_OBJECT_0) fail(3, "the GPU did not answer in 30 seconds");
            if (FAILED(device->GetDeviceRemovedReason())) fail(3, "the graphics device was removed", device->GetDeviceRemovedReason());
            if (n >= USED) check(device->Evict(1, &textures[n]), "Evict");
        }
    }
    // effects: Direct3D's own code for each, as a game has it on its disk. The driver sees one when its frame comes
    std::vector<ID3DBlob*> codes(effects);
    ID3D12PipelineState* wall[SHOWN] = {};
    if (effects) {
        std::atomic<UINT> next_code{ 0 };
        std::vector<std::thread> workers;
        for (UINT n = 0; n < std::max(1u, std::thread::hardware_concurrency()); n++)
            workers.emplace_back([&] {
                for (UINT code = next_code++; code < effects; code = next_code++) effect(code + 1, "PS", "ps_5_0", &codes[code]);
            });
        for (std::thread& worker : workers) worker.join();
    }

    // smoke: the points twice, to read the last step from the one and write the next to the other, turn by turn
    Com<ID3D12PipelineState> step_pipeline;
    Com<ID3D12Resource> points[2];
    Com<ID3D12DescriptorHeap> turns;
    const D3D12_RESOURCE_STATES read_state =
        D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE | D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE;
    UINT turn = 0, turn_size = 0;
    if (steps) {
        Com<ID3DBlob> compute;
        compile(source, "CS", "cs_5_0", &compute);
        D3D12_COMPUTE_PIPELINE_STATE_DESC step_desc{};
        step_desc.pRootSignature = signature.get();
        step_desc.CS = { compute->GetBufferPointer(), compute->GetBufferSize() };
        before = now();
        check(device->CreateComputePipelineState(&step_desc, IID_PPV_ARGS(&step_pipeline)), "CreateComputePipelineState");
        pipeline_ms += (now() - before) * 1000;
        D3D12_RESOURCE_DESC points_desc = picture_desc;
        points_desc.Format = DXGI_FORMAT_R16G16B16A16_FLOAT;
        points_desc.Flags = D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS;
        for (UINT n = 0; n < 2; n++)
            check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &points_desc,
                                                  n ? D3D12_RESOURCE_STATE_UNORDERED_ACCESS : read_state, nullptr,
                                                  IID_PPV_ARGS(&points[n])), "could not create the points");
        D3D12_DESCRIPTOR_HEAP_DESC turns_desc{};
        turns_desc.Type = D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;
        turns_desc.NumDescriptors = 4;
        turns_desc.Flags = D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
        check(device->CreateDescriptorHeap(&turns_desc, IID_PPV_ARGS(&turns)), "CreateDescriptorHeap");
        const UINT size = device->GetDescriptorHandleIncrementSize(D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV);
        turn_size = 2 * size;
        D3D12_CPU_DESCRIPTOR_HANDLE place = turns->GetCPUDescriptorHandleForHeapStart();
        for (UINT n = 0; n < 2; n++) {
            device->CreateShaderResourceView(points[n].get(), nullptr, place);
            place.ptr += size;
            device->CreateUnorderedAccessView(points[1 - n].get(), nullptr, nullptr, place);
            place.ptr += size;
        }
    }
    // Rows and columns that fill the picture. No draw covers another; the balls lie a little over each other
    const UINT things = draws ? draws : balls;
    const UINT columns = std::max(1u, static_cast<UINT>(std::ceil(std::sqrt(things * 16.0 / 9.0))));
    const UINT rows = std::max(1u, (things + columns - 1) / columns);

    D3D12_VIEWPORT viewport = { 0, 0, static_cast<float>(WIDTH), static_cast<float>(HEIGHT), 0, 1 };
    D3D12_RECT scissor = { 0, 0, static_cast<LONG>(WIDTH), static_cast<LONG>(HEIGHT) };
    const float black[4] = { 0, 0, 0, 1 };

    std::vector<double> frame_ms, gpu_ms, cpu_ms, move_ms, make_ms;
    UINT first = 0;                         // textures: the oldest one a frame uses
    UINT64 frame = 0;
    const double start = now();
    double last = start;
    while (last - start < WARM_UP + seconds && (!effects || frame < effects)) {
        struct { UINT iterations; float time; } scene = { iterations, static_cast<float>(last - start) };
        const double making = now();
        if (effects) {
            ID3D12PipelineState*& tile = wall[frame % SHOWN];
            if (tile) tile->Release();
            pipeline_desc.PS = { codes[frame]->GetBufferPointer(), codes[frame]->GetBufferSize() };
            check(device->CreateGraphicsPipelineState(&pipeline_desc, IID_PPV_ARGS(&tile)), "CreateGraphicsPipelineState");
        }
        const double moving = now();
        if (total > USED) {
            ID3D12Pageable *old[NEW], *next[NEW];
            for (UINT n = 0; n < NEW; n++) {
                old[n] = textures[(first + n) % total];
                next[n] = textures[(first + USED + n) % total];
            }
            check(device->Evict(NEW, old), "Evict");
            check(device->MakeResident(NEW, next), "MakeResident");
            first = (first + NEW) % total;
        }
        const double begun = now();
        check(allocator->Reset(), "allocator Reset");
        check(list->Reset(allocator.get(), pipeline.get()), "list Reset");
        list->SetGraphicsRootSignature(signature.get());
        if (total) {
            const UINT which[2] = { first, total };
            ID3D12DescriptorHeap* heaps[] = { list_of_textures.get() };
            list->SetDescriptorHeaps(1, heaps);
            list->SetGraphicsRoot32BitConstants(0, 2, which, 0);
            list->SetGraphicsRootDescriptorTable(1, list_of_textures->GetGPUDescriptorHandleForHeapStart());
        } else if (!draws && !triangles && !steps && !effects) {
            list->SetGraphicsRoot32BitConstants(0, 2, &scene, 0);
        }
        list->RSSetViewports(1, &viewport);
        list->RSSetScissorRects(1, &scissor);
        list->OMSetRenderTargets(1, &view, FALSE, triangles ? &depth_view : nullptr);
        list->EndQuery(times.get(), D3D12_QUERY_TYPE_TIMESTAMP, 0);
        list->ClearRenderTargetView(view, black, 0, nullptr);
        list->IASetPrimitiveTopology(D3D_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        if (triangles) {
            const struct { float time; UINT columns, rows; } place = { scene.time, columns, rows };
            list->SetGraphicsRoot32BitConstants(0, 3, &place, 0);
            list->ClearDepthStencilView(depth_view, D3D12_CLEAR_FLAG_DEPTH, 1.0f, 0, 0, nullptr);
            list->IASetVertexBuffers(0, 1, &corners_view);
            list->IASetIndexBuffer(&order_view);
            list->DrawIndexedInstanced(BALL * 3, balls, 0, 0, 0);
        } else if (total) {
            list->DrawInstanced(6, USED, 0, 0);
        } else if (steps) {
            ID3D12DescriptorHeap* heaps[] = { turns.get() };
            list->SetDescriptorHeaps(1, heaps);
            list->SetComputeRootSignature(signature.get());
            list->SetPipelineState(step_pipeline.get());
            D3D12_GPU_DESCRIPTOR_HANDLE table = turns->GetGPUDescriptorHandleForHeapStart();
            for (UINT n = 0; n < steps; n++) {
                // The time goes by steps and not by the clock, so every run works out the same smoke
                const struct { float time; UINT start; } step = { static_cast<float>(frame * steps + n) * 0.01f, !frame && n < 2 };
                list->SetComputeRoot32BitConstants(0, 2, &step, 0);
                list->SetComputeRootDescriptorTable(1, { table.ptr + turn * turn_size });
                list->Dispatch(WIDTH / 8, HEIGHT / 8, 1);
                D3D12_RESOURCE_BARRIER swap[2]{};
                swap[0].Transition = { points[turn].get(), 0, read_state, D3D12_RESOURCE_STATE_UNORDERED_ACCESS };
                swap[1].Transition = { points[1 - turn].get(), 0, D3D12_RESOURCE_STATE_UNORDERED_ACCESS, read_state };
                list->ResourceBarrier(2, swap);
                turn = 1 - turn;
            }
            list->SetPipelineState(pipeline.get());
            list->SetGraphicsRootDescriptorTable(1, { table.ptr + turn * turn_size });
            list->DrawInstanced(3, 1, 0, 0);
        } else if (effects) {
            for (UINT n = 0; n < SHOWN && wall[n]; n++) {
                const float side = 2.0f / ACROSS;
                const float place[4] = { side * static_cast<float>(n % ACROSS) - 1, 1 - side * static_cast<float>(n / ACROSS),
                                         side * 0.96f, -side * 0.96f };
                list->SetPipelineState(wall[n]);
                list->SetGraphicsRoot32BitConstants(0, 4, place, 0);
                list->DrawInstanced(6, 1, 0, 0);
            }
        } else if (!draws) {
            list->DrawInstanced(3, 1, 0, 0);
        }
        for (UINT n = 0; n < draws; n++) {
            if (n && n % SWITCH == 0) list->SetPipelineState(n / SWITCH % 2 ? pipeline2.get() : pipeline.get());
            const float place[4] = { 2.0f * static_cast<float>(n % columns) / static_cast<float>(columns) - 1,
                                     1 - 2.0f * static_cast<float>(n / columns) / static_cast<float>(rows),
                                     1.8f / static_cast<float>(columns), -1.8f / static_cast<float>(rows) };
            const float color[4] = { static_cast<float>((n + frame) % 256) / 255, static_cast<float>(n % 97) / 96, 0.5f, 1 };
            memcpy(object + static_cast<size_t>(n) * OBJECT, color, sizeof(color));
            list->SetGraphicsRoot32BitConstants(0, 4, place, 0);
            list->SetGraphicsRootConstantBufferView(1, objects->GetGPUVirtualAddress() + static_cast<UINT64>(n) * OBJECT);
            list->DrawInstanced(3, 1, 0, 0);
        }
        list->EndQuery(times.get(), D3D12_QUERY_TYPE_TIMESTAMP, 1);
        list->ResolveQueryData(times.get(), D3D12_QUERY_TYPE_TIMESTAMP, 0, 2, read.get(), 0);
        check(list->Close(), "list Close");
        ID3D12CommandList* lists[] = { list.get() };
        queue->ExecuteCommandLists(1, lists);
        const double handed = now();
        check(queue->Signal(fence.get(), ++frame), "Signal");
        check(fence->SetEventOnCompletion(frame, done), "SetEventOnCompletion");
        if (WaitForSingleObject(done, FRAME_WAIT) != WAIT_OBJECT_0) fail(3, "the GPU did not answer in 30 seconds");
        if (FAILED(device->GetDeviceRemovedReason())) fail(3, "the graphics device was removed", device->GetDeviceRemovedReason());

        const double at = now();
        if (effects ? frame >= SHOWN : at - start >= WARM_UP) {        // a fast driver can be through all effects in the warm-up
            UINT64* stamps = nullptr;
            D3D12_RANGE all = { 0, 2 * sizeof(UINT64) }, none = { 0, 0 };
            if (SUCCEEDED(read->Map(0, &all, reinterpret_cast<void**>(&stamps)))) {
                gpu_ms.push_back(static_cast<double>(stamps[1] - stamps[0]) * 1000.0 / static_cast<double>(ticks));
                read->Unmap(0, &none);
            }
            frame_ms.push_back((at - last) * 1000);
            cpu_ms.push_back((handed - begun) * 1000);
            move_ms.push_back((begun - moving) * 1000);
            make_ms.push_back((moving - making) * 1000);
        }
        last = at;
    }
    CloseHandle(done);
    for (ID3D12Pageable* texture : textures) texture->Release();
    for (ID3D12PipelineState* tile : wall) if (tile) tile->Release();
    for (ID3DBlob* code : codes) code->Release();
    if (!marker.empty()) DeleteFileW(marker.c_str());
    if (frame_ms.size() < 2) fail(2, "the scene drew no frames");

    // The average, and the slowest hundredth of the frames as a frame rate
    const double all_ms = std::accumulate(frame_ms.begin(), frame_ms.end(), 0.0);
    const double gpu_total = std::accumulate(gpu_ms.begin(), gpu_ms.end(), 0.0);
    if (!frames.empty()) {
        std::string lines;
        char number[32];
        for (double ms : frame_ms) { snprintf(number, sizeof(number), "%.3f\n", ms); lines += number; }
        mark(frames, lines);
    }
    const double cpu_total = std::accumulate(cpu_ms.begin(), cpu_ms.end(), 0.0);
    const double move_total = std::accumulate(move_ms.begin(), move_ms.end(), 0.0);
    const double make_total = std::accumulate(make_ms.begin(), make_ms.end(), 0.0);
    std::sort(frame_ms.begin(), frame_ms.end());
    const double slow = frame_ms[std::min(frame_ms.size() - 1, frame_ms.size() * 99 / 100)];
    printf("BENCH: scene=%s version=%d api=d3d12 width=%u height=%u %s=%u seconds=%.1f frames=%zu avg_fps=%.2f "
           "low1_fps=%.2f frame_ms=%.3f gpu_ms=%.3f cpu_ms=%.3f move_ms=%.3f make_ms=%.3f pipeline_ms=%.1f\n",
           name, VERSION, WIDTH, HEIGHT, draws ? "draws" : triangles ? "triangles" : total ? "megabytes" :
           steps ? "steps" : effects ? "effects" : "iterations",
           draws ? draws : triangles ? triangles : total ? megabytes : steps ? steps : effects ? effects : iterations,
           all_ms / 1000, frame_ms.size(), 1000.0 * static_cast<double>(frame_ms.size()) / all_ms,
           1000.0 / slow, all_ms / static_cast<double>(frame_ms.size()),
           gpu_ms.empty() ? 0.0 : gpu_total / static_cast<double>(gpu_ms.size()),
           cpu_total / static_cast<double>(cpu_ms.size()), move_total / static_cast<double>(move_ms.size()),
           make_total / static_cast<double>(make_ms.size()), pipeline_ms);
    return 0;
}

int wmain(int count, wchar_t** arguments) {
    std::wstring scene, marker, frames;
    double seconds = 20;
    UINT iterations = 2048, draws = 20000, triangles = 150000000, megabytes = 9600, steps = 160, effects = 1500;
    bool probing = false;
    for (int n = 1; n < count; n++) {
        const std::wstring name = arguments[n];
        const wchar_t* value = n + 1 < count ? arguments[n + 1] : nullptr;
        if (name == L"--probe") probing = true;
        else if (name == L"--scene" && value) { scene = value; n++; }
        else if (name == L"--seconds" && value) { seconds = wcstod(value, nullptr); n++; }
        else if (name == L"--iterations" && value) { iterations = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--draws" && value) { draws = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--triangles" && value) { triangles = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--megabytes" && value) { megabytes = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--steps" && value) { steps = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--effects" && value) { effects = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--frames" && value) { frames = value; n++; }
        else if (name == L"--marker" && value) { marker = value; n++; }
        else { printf("ERROR: unknown argument\n"); return 1; }
    }
    if (probing) return probe();
    if (scene == L"fill" && seconds >= 1 && iterations >= 1) return run(seconds, { iterations }, marker, frames);
    if (scene == L"draws" && seconds >= 1 && draws >= 1 && draws <= 1000000) return run(seconds, { 0, draws }, marker, frames);
    if (scene == L"shapes" && seconds >= 1 && triangles >= 1 && triangles <= 200000000)
        return run(seconds, { 0, 0, triangles }, marker, frames);
    if (scene == L"textures" && seconds >= 1 && megabytes >= USED * TEXTURE_MB && megabytes <= MOST * TEXTURE_MB)
        return run(seconds, { 0, 0, 0, megabytes }, marker, frames);
    if (scene == L"smoke" && seconds >= 1 && steps >= 1 && steps <= 2000)
        return run(seconds, { 0, 0, 0, 0, steps }, marker, frames);
    if (scene == L"effects" && seconds >= 1 && effects >= 100 && effects <= 20000)
        return run(seconds, { 0, 0, 0, 0, 0, effects }, marker, frames);
    printf("ERROR: give --probe, or --scene fill, draws, shapes, textures, smoke or effects with --seconds of 1 or more\n");
    return 1;
}

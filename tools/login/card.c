// Takes the place of Intel's Vulkan driver in tools/login/trial.sh, and draws with the driver that the Vulkan loader finds,
// which has to be one for the processor. It adds what such a driver lacks: an address on the PCI bus, and compiled shaders
// that a cache could give back.
#include <dlfcn.h>
#include <string.h>
#include <vulkan/vulkan.h>

static PFN_vkGetInstanceProcAddr real;
static PFN_vkGetDeviceProcAddr of_device;
static PFN_vkGetPhysicalDeviceProperties2 properties;
static PFN_vkCreateComputePipelines compile;

VkResult vk_icdNegotiateLoaderICDInterfaceVersion(uint32_t *version) { (void)version; return VK_SUCCESS; }

static void placed(VkPhysicalDevice device, VkPhysicalDeviceProperties2 *out) {
    VkBaseOutStructure *first = out->pNext;
    VkPhysicalDevicePCIBusInfoPropertiesEXT *place = NULL;
    if (first && first->sType == VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PCI_BUS_INFO_PROPERTIES_EXT) { place = (void *)first; out->pNext = first->pNext; }
    properties(device, out);
    if (place) { out->pNext = place; place->pciDomain = place->pciBus = place->pciDevice = place->pciFunction = 0; }
}

static VkResult compiled(VkDevice device, VkPipelineCache cache, uint32_t count, const VkComputePipelineCreateInfo *wanted, const VkAllocationCallbacks *memory, VkPipeline *out) {
    VkComputePipelineCreateInfo one = *wanted;
    one.flags &= ~(VkPipelineCreateFlags)VK_PIPELINE_CREATE_FAIL_ON_PIPELINE_COMPILE_REQUIRED_BIT;
    return compile(device, cache, count, &one, memory, out);
}

static PFN_vkVoidFunction in_place(const char *name, PFN_vkVoidFunction found) {
    if (strcmp(name, "vkCreateComputePipelines")) return found;
    compile = (PFN_vkCreateComputePipelines)found;
    return (PFN_vkVoidFunction)compiled;
}

static PFN_vkVoidFunction device_call(VkDevice device, const char *name) { return in_place(name, of_device(device, name)); }

PFN_vkVoidFunction vk_icdGetInstanceProcAddr(VkInstance instance, const char *name) {
    if (!real) real = (PFN_vkGetInstanceProcAddr)dlsym(dlopen("libvulkan.so.1", RTLD_NOW | RTLD_GLOBAL), "vkGetInstanceProcAddr");
    PFN_vkVoidFunction found = real(instance, name);
    if (!strcmp(name, "vkGetPhysicalDeviceProperties2")) { properties = (PFN_vkGetPhysicalDeviceProperties2)found; return (PFN_vkVoidFunction)placed; }
    if (!strcmp(name, "vkGetDeviceProcAddr")) { of_device = (PFN_vkGetDeviceProcAddr)found; return (PFN_vkVoidFunction)device_call; }
    return in_place(name, found);
}

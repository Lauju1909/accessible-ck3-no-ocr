using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

// Consulta solo metadatos; no sigue el enlace final ni abre el contenido.
public static class AacDevPathInfo
{
    [StructLayout(LayoutKind.Sequential)]
    private struct AttributeTag { public uint Attributes; public uint Tag; }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern SafeFileHandle CreateFile(string path, uint access, uint share,
        IntPtr security, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetFileInformationByHandleEx(SafeFileHandle file, int infoClass,
        out AttributeTag info, uint size);
    public static bool IsCloudPlaceholder(string path)
    {
        using (var file = CreateFile(path, 0x80, 7, IntPtr.Zero, 3, 0x02200000, IntPtr.Zero))
        {
            if (file.IsInvalid) throw new Win32Exception(Marshal.GetLastWin32Error());
            AttributeTag info;
            if (!GetFileInformationByHandleEx(file, 9, out info, 8))
                throw new Win32Exception(Marshal.GetLastWin32Error());
            return (info.Tag & ~0x0000F000u) == 0x9000001Au;
        }
    }
}

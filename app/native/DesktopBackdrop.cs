// Windows Composition background, below the WebView child: no screen capture.
using System;
using System.Collections.Generic;
using System.Numerics;
using System.Runtime.InteropServices;
using Windows.Foundation;
using Windows.Graphics.Effects;
using Windows.UI.Composition;

namespace EchoCue.Native {
 [ComImport, Guid("29E691FA-4567-4DCA-B319-D0F207EB6807"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 interface IDesktopInterop { void CreateDesktopWindowTarget(IntPtr hwnd, [MarshalAs(UnmanagedType.Bool)] bool topmost, out IntPtr target); }
 [ComImport, Guid("A1BEA8BA-D726-4663-8129-6B5E7927FFA6"), InterfaceType(ComInterfaceType.InterfaceIsIInspectable)]
 interface ITarget { Visual Root { get; set; } }
 [ComImport, Guid("2FC57384-A068-44D7-A331-30982FCF7177"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
 public interface IEffectInterop {
  Guid GetEffectId();
  void GetNamedPropertyMapping([MarshalAs(UnmanagedType.LPWStr)] string name, out uint index, out uint mapping);
  uint GetPropertyCount();
  IntPtr GetProperty(uint index);
  IGraphicsEffectSource GetSource(uint index);
  uint GetSourceCount();
 }
 [ComImport, Guid("629BDBC8-D932-4FF4-96B9-8D96C5C1E858"), InterfaceType(ComInterfaceType.InterfaceIsIInspectable)]
 interface IPropertyFactory {
  IntPtr CreateEmpty(); IntPtr CreateUInt8(byte value); IntPtr CreateInt16(short value); IntPtr CreateUInt16(ushort value);
  IntPtr CreateInt32(int value); IntPtr CreateUInt32(uint value); IntPtr CreateInt64(long value); IntPtr CreateUInt64(ulong value); IntPtr CreateSingle(float value);
 }
 [ComVisible(true), ClassInterface(ClassInterfaceType.None)]
 public sealed class Gaussian : IGraphicsEffect, IGraphicsEffectSource, IEffectInterop {
  public string Name { get; set; }
  public IGraphicsEffectSource Source { get; set; }
  public Guid GetEffectId() { return new Guid("1FEB6D69-2FE6-4AC9-8C58-1D7F93E7A6A5"); }
  public void GetNamedPropertyMapping(string name, out uint index, out uint mapping) {
   if (name != "BlurAmount") throw new ArgumentException("Unknown effect property");
   index = 0; mapping = 1;
  }
  public uint GetPropertyCount() { return 3; }
  public IntPtr GetProperty(uint index) {
   if(index>2)throw new ArgumentOutOfRangeException("index");
   var factory=(IPropertyFactory)System.Runtime.InteropServices.WindowsRuntime.WindowsRuntimeMarshal.GetActivationFactory(typeof(PropertyValue));
   IntPtr boxed=index==0?factory.CreateSingle(0f):factory.CreateUInt32(1);
   Guid iid=new Guid("4BD682DD-7554-40E9-9A9B-82654EDE7E62");IntPtr property;
   try { Marshal.ThrowExceptionForHR(Marshal.QueryInterface(boxed,ref iid,out property));return property; }
   finally { Marshal.Release(boxed); }
  }
  public IGraphicsEffectSource GetSource(uint index) { if (index != 0) throw new ArgumentOutOfRangeException("index"); return Source; }
  public uint GetSourceCount() { return 1; }
 }
 public sealed class DesktopBackdrop : IDisposable {
  [StructLayout(LayoutKind.Sequential)] struct QueueOptions { public int size, thread, apartment; }
  [DllImport("CoreMessaging.dll")] static extern int CreateDispatcherQueueController(QueueOptions options, out IntPtr controller);
  [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute, ref int value, int size);
  readonly IntPtr hwnd;
  IntPtr queue;
  Compositor compositor;
  ITarget target;
  ContainerVisual root;
  CompositionEffectFactory factory;
  CompositionEffectBrush brush;
  CompositionBackdropBrush backdrop;
  readonly List<CompositionObject> shapes=new List<CompositionObject>();
  float[] previousRectangles;
  public DesktopBackdrop(IntPtr window) {
   hwnd = window;
   try {
   Marshal.ThrowExceptionForHR(CreateDispatcherQueueController(new QueueOptions {size=12,thread=2,apartment=0},out queue));
   int enabled = 1;
   Marshal.ThrowExceptionForHR(DwmSetWindowAttribute(hwnd,17,ref enabled,4));
   compositor = new Compositor();
   IntPtr raw;
   ((IDesktopInterop)(object)compositor).CreateDesktopWindowTarget(hwnd,false,out raw);
   try { target=(ITarget)Marshal.GetObjectForIUnknown(raw); } finally { Marshal.Release(raw); }
   root=compositor.CreateContainerVisual(); target.Root=root;
   factory=compositor.CreateEffectFactory(new Gaussian { Name="Frost", Source=new CompositionEffectSourceParameter("Desktop") },new string[]{"Frost.BlurAmount"});
   brush=factory.CreateBrush();
   backdrop=compositor.CreateHostBackdropBrush();
   brush.SetSourceParameter("Desktop",backdrop);
   } catch { Dispose(); throw; }
  }
  public void Update(float amount, float[] rectangles) {
   root.IsVisible=amount>0;
   if (amount <= 0) return;
   brush.Properties.InsertScalar("Frost.BlurAmount",Math.Min(100,amount)*.4f);
   bool same=previousRectangles!=null && previousRectangles.Length==rectangles.Length;
   if(same)for(int i=0;i<rectangles.Length;i++)if(rectangles[i]!=previousRectangles[i]){same=false;break;}
   if(same)return;
   root.Children.RemoveAll();
   foreach(var item in shapes)item.Dispose();shapes.Clear();
   previousRectangles=(float[])rectangles.Clone();
   for(int i=0;i+4<rectangles.Length;i+=5) {
    float width=rectangles[i+2],height=rectangles[i+3];
    if(width<=0 || height<=0)continue;
    var visual=compositor.CreateSpriteVisual();
    visual.Size=new Vector2(width,height);visual.Offset=new Vector3(rectangles[i],rectangles[i+1],0);
    var geometry=compositor.CreateRoundedRectangleGeometry();geometry.Size=visual.Size;
    geometry.CornerRadius=new Vector2(rectangles[i+4]);
    var clip=compositor.CreateGeometricClip(geometry);
    visual.Clip=clip;visual.Brush=brush;
    root.Children.InsertAtTop(visual);
    shapes.Add(visual);shapes.Add(clip);shapes.Add(geometry);
   }
  }
  public void Dispose() {
   if(target!=null)target.Root=null;
   foreach(var item in shapes)item.Dispose();shapes.Clear();
   if(brush!=null)brush.Dispose();if(backdrop!=null)backdrop.Dispose();if(factory!=null)factory.Dispose();
   if(root!=null)root.Dispose();if(compositor!=null)compositor.Dispose();
   if(queue!=IntPtr.Zero){Marshal.Release(queue);queue=IntPtr.Zero;}
   int disabled=0;DwmSetWindowAttribute(hwnd,17,ref disabled,4);
  }
 }
}

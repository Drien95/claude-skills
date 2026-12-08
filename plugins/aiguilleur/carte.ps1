# Carte de démarrage de l'aiguilleur. Données : variable AIGUILLEUR_CARTE_DONNEES (JSON). -Png : image sans fenêtre.
param([string]$Png, [int]$Secondes = 20)
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
$d = $env:AIGUILLEUR_CARTE_DONNEES | ConvertFrom-Json
if (-not $d) { exit 0 }
function Protect-Texte($t) { [Security.SecurityElement]::Escape([string]$t) }
$ns = 'xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"'
$puces = (@($d.puces) | Select-Object -First 12 | ForEach-Object { "<Border Background='#22FFFFFF' BorderBrush='#44E8C46A' BorderThickness='1' CornerRadius='11' Padding='10,3' Margin='0,0,6,6'><TextBlock Text='$(Protect-Texte $_)' Foreground='#F4F1E6' FontSize='12'/></Border>" }) -join ''
function New-Bandeau($fond, $encre, $titre, $texte) { "<Border Background='$fond' CornerRadius='8' Padding='12,8' Margin='0,6,0,0'><TextBlock Foreground='$encre' FontSize='13' TextWrapping='Wrap'><Run Text='$titre' FontWeight='Bold'/><Run Text='$(Protect-Texte $texte)'/></TextBlock></Border>" }
$etat = (@($d.ecarts) | Where-Object { $_ } | Select-Object -First 4 | ForEach-Object { New-Bandeau '#33FFB454' '#FFD59A' '▲  ÉCART  ' $_ }) -join ''
if (-not $etat) { $etat = New-Bandeau '#2A6FE3A5' '#A8F0C8' '✓  ' 'aucun écart' }
$points = @(@(8,62),@(34,50),@(58,55),@(76,34),@(104,28),@(122,8),@(92,60))
$etoiles = "<Canvas Width='130' Height='70' Opacity='0.55'><Polyline Points='8,62 34,50 58,55 76,34 104,28 122,8' Stroke='#8FA8FF' StrokeThickness='0.8'/><Polyline Points='58,55 92,60 104,28' Stroke='#8FA8FF' StrokeThickness='0.8'/>" + (($points | ForEach-Object { "<Ellipse Width='5' Height='5' Fill='#FFFFFF' Canvas.Left='$($_[0]-2.5)' Canvas.Top='$($_[1]-2.5)'/>" }) -join '') + "</Canvas>"
$carte = @"
<Border Width='522' CornerRadius='16' BorderThickness='1.5' Margin='18'>
 <Border.BorderBrush><LinearGradientBrush StartPoint='0,0' EndPoint='1,1'><GradientStop Color='#FFF3C4' Offset='0'/><GradientStop Color='#E8C46A' Offset='0.45'/><GradientStop Color='#8A6A25' Offset='1'/></LinearGradientBrush></Border.BorderBrush>
 <Border.Background><LinearGradientBrush StartPoint='0,0' EndPoint='1,1'><GradientStop Color='#F20B0E24' Offset='0'/><GradientStop Color='#F21C2152' Offset='0.7'/><GradientStop Color='#F23A2458' Offset='1'/></LinearGradientBrush></Border.Background>
 <Border.Effect><DropShadowEffect BlurRadius='22' ShadowDepth='4' Opacity='0.55'/></Border.Effect>
 <Grid>
  <Border HorizontalAlignment='Right' VerticalAlignment='Top' Margin='0,18,34,0'>$etoiles</Border>
  <StackPanel Margin='22,18,22,18'>
   <TextBlock Text='$(Protect-Texte $d.titre)' Foreground='#E8C46A' FontFamily='Palatino Linotype' FontSize='13' FontWeight='Bold'/>
   <TextBlock Foreground='#FFFFFF' FontSize='30' FontWeight='Light' Margin='0,6,0,0'><Run Text='$(Protect-Texte $d.modele)'/><Run Text='  $(Protect-Texte $d.effort)' Foreground='#E8C46A' FontWeight='SemiBold'/></TextBlock>
   <TextBlock Text='$(Protect-Texte $d.detail)' Foreground='#9AA0C8' FontSize='12' Margin='0,0,0,12'/>
   <WrapPanel>$puces</WrapPanel>
   $etat
  </StackPanel>
  <TextBlock Name='tableau' Text='tableau de bord  ›' Foreground='#E8C46A' FontSize='12' Padding='8,4' Cursor='Hand' Background='Transparent' HorizontalAlignment='Right' VerticalAlignment='Top' Margin='0,6,34,0'/>
  <TextBlock Name='fermer' Text='✕' Foreground='#9AA0C8' FontSize='14' Padding='8,4' Cursor='Hand' Background='Transparent' HorizontalAlignment='Right' VerticalAlignment='Top' Margin='0,6,6,0'/>
 </Grid>
</Border>
"@
if ($Png) {
  $f = [Windows.Markup.XamlReader]::Parse("<Border $ns Background='#3B4252'>$carte</Border>")
  $f.Measure([Windows.Size]::new(600, 1000)); $f.Arrange([Windows.Rect]::new($f.DesiredSize)); $f.UpdateLayout()
  $bmp = [Windows.Media.Imaging.RenderTargetBitmap]::new([int]$f.ActualWidth, [int]$f.ActualHeight, 96, 96, [Windows.Media.PixelFormats]::Pbgra32)
  $bmp.Render($f)
  $enc = [Windows.Media.Imaging.PngBitmapEncoder]::new(); $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
  $flux = [IO.File]::Create($Png); $enc.Save($flux); $flux.Close()
  exit 0
}
$w = [Windows.Markup.XamlReader]::Parse("<Window $ns WindowStyle='None' AllowsTransparency='True' Background='Transparent' Topmost='True' ShowInTaskbar='False' ShowActivated='False' SizeToContent='WidthAndHeight' Opacity='0' Cursor='SizeAll'>$carte</Window>")
$dossier = if ($env:AIGUILLEUR_ETAT) { $env:AIGUILLEUR_ETAT } else { Join-Path $env:USERPROFILE '.aiguilleur' }
$memo = Join-Path $dossier 'bandeau_position.txt'
$inv = [Globalization.CultureInfo]::InvariantCulture
$min = [Windows.Threading.DispatcherTimer]::new(); $min.Interval = [TimeSpan]::FromSeconds($Secondes)
$min.Add_Tick({ $min.Stop(); $w.Close() })
$w.Add_ContentRendered({
  $z = [Windows.SystemParameters]::WorkArea
  $x = $z.Right - $w.ActualWidth; $y = $z.Bottom - $w.ActualHeight
  $v = if (Test-Path $memo) { [IO.File]::ReadAllText($memo).Split(';') } else { @() }
  $px = 0.0; $py = 0.0
  if ($v.Count -eq 2 -and [double]::TryParse($v[0], 'Float', $inv, [ref]$px) -and [double]::TryParse($v[1], 'Float', $inv, [ref]$py)) {
    # ramenée dans les écrans présents
    $gx = [Windows.SystemParameters]::VirtualScreenLeft; $gy = [Windows.SystemParameters]::VirtualScreenTop
    $x = [Math]::Max($gx, [Math]::Min($px, $gx + [Windows.SystemParameters]::VirtualScreenWidth - $w.ActualWidth))
    $y = [Math]::Max($gy, [Math]::Min($py, $gy + [Windows.SystemParameters]::VirtualScreenHeight - $w.ActualHeight))
  }
  $w.Left = $x; $w.Top = $y
  $w.BeginAnimation([Windows.Window]::OpacityProperty, [Windows.Media.Animation.DoubleAnimation]::new(0, 1, [TimeSpan]::FromMilliseconds(450)))
  $min.Start()
})
$w.Add_MouseLeftButtonDown({
  $min.Stop(); $w.DragMove()
  [void][IO.Directory]::CreateDirectory($dossier)
  [IO.File]::WriteAllText($memo, [string]::Format($inv, '{0};{1}', $w.Left, $w.Top))
})
$w.Add_MouseEnter({ $min.Stop() })
$w.Add_MouseLeave({ $min.Start() })
$w.FindName('fermer').Add_MouseLeftButtonDown({ param($o, $e) $e.Handled = $true; $w.Close() })
$w.FindName('tableau').Add_MouseLeftButtonDown({ param($o, $e)
  $e.Handled = $true
  $p = [Diagnostics.ProcessStartInfo]::new('powershell.exe', "-NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\tableau.ps1`"")
  $p.UseShellExecute = $false; $p.CreateNoWindow = $true
  [void][Diagnostics.Process]::Start($p); $w.Close()
})
[void]$w.ShowDialog()

# Tableau de bord des sessions Claude Code. Les données viennent de tableau.py --flux (une ligne JSON par relevé).
# -Png <fichier> : un relevé rendu en image, sans fenêtre. -Releve <json> : rendre ce relevé au lieu du vrai.
param([string]$Png, [string]$Releve)
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
$ns = 'xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"'
$python = if ($env:AIGUILLEUR_PYTHON) { $env:AIGUILLEUR_PYTHON } else { 'python' }
$lecteur = Join-Path $PSScriptRoot 'tableau.py'

$points = @(@(8,62),@(34,50),@(58,55),@(76,34),@(104,28),@(122,8),@(92,60))
$etoiles = "<Canvas Width='130' Height='70' Opacity='0.55'><Polyline Points='8,62 34,50 58,55 76,34 104,28 122,8' Stroke='#8FA8FF' StrokeThickness='0.8'/><Polyline Points='58,55 92,60 104,28' Stroke='#8FA8FF' StrokeThickness='0.8'/>" + (($points | ForEach-Object { "<Ellipse Width='5' Height='5' Fill='#FFFFFF' Canvas.Left='$($_[0]-2.5)' Canvas.Top='$($_[1]-2.5)'/>" }) -join '') + "</Canvas>"
$bouton = "Foreground='#9AA0C8' FontSize='14' Padding='8,4' Cursor='Hand' Background='Transparent'"
$fenetre = @"
<Border Width='640' CornerRadius='16' BorderThickness='1.5' Margin='18'>
 <Border.BorderBrush><LinearGradientBrush StartPoint='0,0' EndPoint='1,1'><GradientStop Color='#FFF3C4' Offset='0'/><GradientStop Color='#E8C46A' Offset='0.45'/><GradientStop Color='#8A6A25' Offset='1'/></LinearGradientBrush></Border.BorderBrush>
 <Border.Background><LinearGradientBrush StartPoint='0,0' EndPoint='1,1'><GradientStop Color='#FC0B0E24' Offset='0'/><GradientStop Color='#FC1C2152' Offset='0.7'/><GradientStop Color='#FC3A2458' Offset='1'/></LinearGradientBrush></Border.Background>
 <Border.Effect><DropShadowEffect BlurRadius='22' ShadowDepth='4' Opacity='0.55'/></Border.Effect>
 <Grid>
  <Border HorizontalAlignment='Right' VerticalAlignment='Top' Margin='0,26,30,0'>$etoiles</Border>
  <StackPanel Margin='22,18,22,16'>
   <TextBlock Text='TABLEAU DE BORD  ·  SESSIONS CLAUDE CODE' Foreground='#E8C46A' FontFamily='Palatino Linotype' FontSize='13' FontWeight='Bold'/>
   <TextBlock Name='resume' Text='lecture des journaux…' Foreground='#FFFFFF' FontSize='20' FontWeight='Light' Margin='0,6,0,14'/>
   <ScrollViewer Name='defile' VerticalScrollBarVisibility='Auto'><StackPanel Name='lignes'/></ScrollViewer>
   <TextBlock Text='Fils cloud : non visibles depuis ce PC (claude.ai/code). Jetons comptés depuis le début de chaque conversation.' Foreground='#9AA0C8' FontSize='11' TextWrapping='Wrap' Margin='0,6,0,0'/>
   <TextBlock Name='heure' Foreground='#6F75A0' FontSize='11'/>
  </StackPanel>
  <StackPanel Orientation='Horizontal' HorizontalAlignment='Right' VerticalAlignment='Top' Margin='0,6,6,0'>
   <TextBlock Name='epingle' Text='au premier plan ✓' Foreground='#9AA0C8' FontSize='11' Padding='8,6' Cursor='Hand' Background='Transparent'/>
   <TextBlock Name='reduire' Text='—' $bouton/>
   <TextBlock Name='fermer' Text='✕' $bouton/>
  </StackPanel>
 </Grid>
</Border>
"@

# Gabarit d'une ligne : les valeurs sont posées en .Text, jamais collées dans le XAML.
$gabarit = @"
<Border $ns Background='#18FFFFFF' BorderBrush='#33E8C46A' BorderThickness='1' CornerRadius='10' Padding='14,10' Margin='0,0,0,8'>
 <Grid>
  <Grid.ColumnDefinitions><ColumnDefinition Width='*'/><ColumnDefinition Width='Auto'/></Grid.ColumnDefinitions>
  <StackPanel>
   <StackPanel Orientation='Horizontal'>
    <Ellipse Name='point' Width='9' Height='9' Margin='0,0,8,0' VerticalAlignment='Center'/>
    <TextBlock Name='titre' Foreground='#FFFFFF' FontSize='16' FontWeight='SemiBold' MaxWidth='260' TextTrimming='CharacterEllipsis'/>
    <Border Name='remote' Background='#2A8FA8FF' BorderBrush='#668FA8FF' BorderThickness='1' CornerRadius='8' Padding='7,1' Margin='10,0,0,0' VerticalAlignment='Center'><TextBlock Text='Remote Control' Foreground='#C9D4FF' FontSize='10'/></Border>
   </StackPanel>
   <TextBlock Name='sous' Foreground='#9AA0C8' FontSize='11' Margin='17,1,0,4'/>
   <TextBlock Margin='17,0,0,0' FontSize='14'><Run Name='modele' Foreground='#F4F1E6'/><Run Text=' '/><Run Name='effort' Foreground='#E8C46A' FontWeight='SemiBold'/><Run Text='   '/><Run Name='conseiller' Foreground='#9AA0C8' FontSize='11'/></TextBlock>
   <TextBlock Name='agents' Foreground='#A8F0C8' FontSize='11' Margin='17,3,0,0' MaxWidth='370' TextWrapping='Wrap' HorizontalAlignment='Left'/>
  </StackPanel>
  <StackPanel Grid.Column='1' VerticalAlignment='Center'>
   <TextBlock Name='jetons' Foreground='#E8C46A' FontSize='24' FontWeight='Light' HorizontalAlignment='Right'/>
   <TextBlock Name='detail' Foreground='#9AA0C8' FontSize='11' HorizontalAlignment='Right'/>
   <TextBlock Name='contexte' Foreground='#9AA0C8' FontSize='11' HorizontalAlignment='Right'/>
  </StackPanel>
 </Grid>
</Border>
"@

function Update-Tableau($racine, $r) {
  if ($r.erreur) { $racine.FindName('heure').Text = $r.erreur; return }  # on garde les dernières lignes
  $liste = $racine.FindName('lignes'); $liste.Children.Clear()
  $racine.FindName('resume').Text = $r.resume
  $racine.FindName('heure').Text = "mis à jour à $($r.heure)"
  foreach ($l in @($r.lignes)) {
    if (-not $l) { continue }
    $v = [Windows.Markup.XamlReader]::Parse($gabarit)
    foreach ($nom in 'titre','sous','modele','effort','conseiller','agents','jetons','detail','contexte') { $v.FindName($nom).Text = [string]$l.$nom }
    $v.FindName('point').Fill = if ($l.travaille) { '#6FE3A5' } else { '#6F75A0' }
    if (-not $l.remote) { $v.FindName('remote').Visibility = 'Collapsed' }
    if (-not $l.agents) { $v.FindName('agents').Visibility = 'Collapsed' }
    [void]$liste.Children.Add($v)
  }
}

if ($Png) {
  $texte = if ($Releve) { [IO.File]::ReadAllText($Releve) } else { & $python -B $lecteur --json | Out-String }
  $f = [Windows.Markup.XamlReader]::Parse("<Border $ns Background='#3B4252'>$fenetre</Border>")
  Update-Tableau $f.Child ($texte | ConvertFrom-Json)
  $f.Measure([Windows.Size]::new(700, 2000)); $f.Arrange([Windows.Rect]::new($f.DesiredSize)); $f.UpdateLayout()
  $bmp = [Windows.Media.Imaging.RenderTargetBitmap]::new([int]($f.ActualWidth * 2), [int]($f.ActualHeight * 2), 192, 192, [Windows.Media.PixelFormats]::Pbgra32)
  $bmp.Render($f)
  $enc = [Windows.Media.Imaging.PngBitmapEncoder]::new(); $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
  $sortie = [IO.File]::Create($Png); $enc.Save($sortie); $sortie.Close()
  exit 0
}

# une seule fenêtre à la fois
$neuve = $false
$verrou = [Threading.Mutex]::new($true, 'Local\AiguilleurTableauDeBord', [ref]$neuve)
if (-not $neuve) { exit 0 }

$w = [Windows.Markup.XamlReader]::Parse("<Window $ns Title='Tableau de bord Claude' WindowStyle='None' AllowsTransparency='True' Background='Transparent' Topmost='True' SizeToContent='WidthAndHeight' Cursor='SizeAll'>$fenetre</Window>")
$w.FindName('defile').MaxHeight = [Windows.SystemParameters]::WorkArea.Height - 220
$dossier = if ($env:AIGUILLEUR_ETAT) { $env:AIGUILLEUR_ETAT } else { Join-Path $env:USERPROFILE '.aiguilleur' }
$memo = Join-Path $dossier 'tableau_position.txt'
$inv = [Globalization.CultureInfo]::InvariantCulture

$w.Add_ContentRendered({
  $z = [Windows.SystemParameters]::WorkArea
  $x = $z.Right - $w.ActualWidth; $y = $z.Top
  $v = if (Test-Path $memo) { [IO.File]::ReadAllText($memo).Split(';') } else { @() }
  $px = 0.0; $py = 0.0
  if ($v.Count -eq 2 -and [double]::TryParse($v[0], 'Float', $inv, [ref]$px) -and [double]::TryParse($v[1], 'Float', $inv, [ref]$py)) {
    # ramenée dans les écrans présents
    $gx = [Windows.SystemParameters]::VirtualScreenLeft; $gy = [Windows.SystemParameters]::VirtualScreenTop
    $x = [Math]::Max($gx, [Math]::Min($px, $gx + [Windows.SystemParameters]::VirtualScreenWidth - $w.ActualWidth))
    $y = [Math]::Max($gy, [Math]::Min($py, $gy + [Windows.SystemParameters]::VirtualScreenHeight - $w.ActualHeight))
  }
  $w.Left = $x; $w.Top = $y
})
# la fenêtre grandit avec le nombre de sessions : elle reste dans l'écran
$w.Add_SizeChanged({
  $bas = [Windows.SystemParameters]::VirtualScreenTop + [Windows.SystemParameters]::VirtualScreenHeight
  if ($w.Top + $w.ActualHeight -gt $bas) { $w.Top = [Math]::Max([Windows.SystemParameters]::VirtualScreenTop, $bas - $w.ActualHeight) }
})
$w.Add_MouseLeftButtonDown({
  $w.DragMove()
  [void][IO.Directory]::CreateDirectory($dossier)
  [IO.File]::WriteAllText($memo, [string]::Format($inv, '{0};{1}', $w.Left, $w.Top))
})
$w.FindName('fermer').Add_MouseLeftButtonDown({ param($o, $e) $e.Handled = $true; $w.Close() })
$w.FindName('reduire').Add_MouseLeftButtonDown({ param($o, $e) $e.Handled = $true; $w.WindowState = 'Minimized' })
$w.FindName('epingle').Add_MouseLeftButtonDown({ param($o, $e)
  $e.Handled = $true; $w.Topmost = -not $w.Topmost
  $o.Text = if ($w.Topmost) { 'au premier plan ✓' } else { 'au premier plan ✗' }
})

$p = [Diagnostics.ProcessStartInfo]::new($python, "-B `"$lecteur`" --flux 4")
$p.UseShellExecute = $false; $p.CreateNoWindow = $true; $p.RedirectStandardOutput = $true
try { $flux = [Diagnostics.Process]::Start($p) } catch { $flux = $null; $w.FindName('resume').Text = "Python introuvable : $python" }
$minuteur = [Windows.Threading.DispatcherTimer]::new(); $minuteur.Interval = [TimeSpan]::FromMilliseconds(500)
if ($flux) {
  $script:attente = $flux.StandardOutput.ReadLineAsync()
  $minuteur.Add_Tick({
    if (-not $script:attente.IsCompleted) { return }
    $ligne = $script:attente.Result
    if ($null -eq $ligne) { $minuteur.Stop(); $w.FindName('resume').Text = 'lecture arrêtée : rouvrir le tableau'; return }
    Update-Tableau $w ($ligne | ConvertFrom-Json)
    $script:attente = $flux.StandardOutput.ReadLineAsync()
  })
  $minuteur.Start()
}
try { [void]$w.ShowDialog() }
finally { $minuteur.Stop(); if ($flux -and -not $flux.HasExited) { $flux.Kill() } }

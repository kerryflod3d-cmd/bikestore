# V6: verify local resources; no network connection required.
$media = Join-Path $PSScriptRoot 'bicicletas\static\bicicletas\media'
$required = @('campaign.webp','mtb.webp','ruta.webp','urbana.webp','bmx.webp','electrica.webp','infantil.webp','product-fallback.svg')
$missing = @($required | Where-Object { -not (Test-Path (Join-Path $media $_)) })
if ($missing.Count -gt 0) { throw ('Faltan recursos V6: ' + ($missing -join ', ') + '. Extraiga nuevamente el parche.') }
Write-Host 'BikeStore V6: recursos locales completos. No hay nada que descargar.'

# DirectX (.x) Import/Export Plugin for Blender

Bu Blender eklentisi DirectX (.x) dosyalarını import ve export etmenizi sağlar.

## Kurulum

1. Blender'ı açın
2. Edit > Preferences > Add-ons menüsüne gidin
3. "Install..." butonuna tıklayın
4. Bu klasörü zip olarak seçin veya doğrudan addon klasörüne kopyalayın
5. Eklentiyi etkinleştirin

## Kullanım

### Import
- File > Import > DirectX (.x) menüsünden .x dosyasını seçin
- Veya 3D Viewport'ta sağ taraftaki DirectX panelinden "Import .x File" butonunu kullanın

### Export
- File > Export > DirectX (.x) menüsünden export edin
- Veya DirectX panelinden "Export .x File" butonunu kullanın
- Sadece seçili objeleri export etmek için "Export Selected" butonunu kullanın

## Özellikler

- ✅ Mesh geometrisi import/export
- ✅ Material bilgileri
- ✅ UV koordinatları
- ✅ Çokgen yüzeyleri üçgenlere dönüştürme
- ✅ Kullanıcı dostu arayüz paneli

## Desteklenen Format

DirectX Text (.x) format - ASCII metin tabanlı .x dosyaları

## Test

Plugin'i test etmek için basit bir .x dosyası oluşturun:

```
xof 0303txt 0032

Mesh TestCube {
  8;
  -1.0;-1.0;-1.0;,
   1.0;-1.0;-1.0;,
   1.0; 1.0;-1.0;,
  -1.0; 1.0;-1.0;,
  -1.0;-1.0; 1.0;,
   1.0;-1.0; 1.0;,
   1.0; 1.0; 1.0;,
  -1.0; 1.0; 1.0;;
  
  12;
  3;0,1,2;,
  3;0,2,3;,
  3;4,7,6;,
  3;4,6,5;,
  3;0,4,5;,
  3;0,5,1;,
  3;2,6,7;,
  3;2,7,3;,
  3;0,3,7;,
  3;0,7,4;,
  3;1,5,6;,
  3;1,6,2;;
}
```
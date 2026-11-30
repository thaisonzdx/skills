# event-photo-sort — sắp xếp album ảnh sự kiện

Gộp ảnh của một sự kiện chụp bằng nhiều máy thành một dòng thời gian đúng: tìm máy lệch giờ (kể cả bằng cách nhìn grid ảnh), đổi tên thành `IMG_YYYYMMDDHHMMSS.JPG` theo giờ chụp thật, chỉnh mọi thông tin ngày giờ (EXIF/XMP/IPTC, Created/Modified trên Finder) theo tên file, và nếu muốn thì chia ảnh vào thư mục theo từng đoạn sự kiện.

## Cài

```sh
npx skills add thaisonzdx/skills --skill event-photo-sort
brew install exiftool ffmpeg
```

## Cách dùng

1. Chép ảnh của **một sự kiện** vào một thư mục (mặc định `input/` trong project, hoặc thư mục bất kỳ).
2. Nhắn agent (Claude Code, Copilot, Codex…), ví dụ:
   > xử lý loạt ảnh mới trong ~/Pictures/devfest-2026

   hoặc gõ `/event-photo-sort`.
3. Agent phân tích ảnh, tạo grid để tự nhìn, rồi hỏi bạn một lượt:
   - Ngày sự kiện.
   - Máy nào lệch giờ, lệch bao nhiêu (kèm cặp ảnh làm bằng chứng).
   - Xử lý ảnh không có giờ chụp thế nào.
   - Để ảnh chung một thư mục hay chia theo đoạn (đón khách, khai mạc, talk…).
   - Bạn đã backup chưa.
4. Trả lời và bấm **Allow** khi agent xin chạy lệnh. Agent chạy thử, đổi tên, chỉnh ngày giờ, kiểm tra lại và tóm tắt.

## Kết quả

| Gì | Ở đâu |
|---|---|
| Ảnh đã đổi tên & chỉnh ngày | `<thư mục>/IMG_*.JPG` (hoặc `<thư mục>/01_.../` nếu chia đoạn) |
| Ảnh trùng giây | `IMG_..._1.JPG`, `IMG_..._2.JPG` |
| Ảnh không xác định được giờ | `<thư mục>/_xu_ly_sau/` (giữ tên cũ) |
| Nhật ký tên cũ → tên mới | `<thư mục>/_logs/*.csv` |
| Grid ảnh agent đã xem | `<thư mục>/_grids/` (xoá được) |

## Grid ảnh

`grid.py` dùng ffmpeg ghép ảnh thành các tờ 5×4, mỗi ô có sọc màu theo máy. Agent nhìn grid để:

- thấy máy nào đang chụp cảnh mà các máy khác đã qua (lệch giờ),
- tìm cùng một khoảnh khắc ở hai máy để tính độ lệch chính xác (`offset.py`),
- đặt ảnh mất EXIF vào đúng chỗ,
- kiểm tra album sau khi đổi tên, và tìm ranh giới các đoạn sự kiện.

Bản ffmpeg mặc định của Homebrew không có `drawtext`, nên ô không có chữ; mỗi tờ có file `.txt` đi kèm ghi vị trí ô → giờ, máy, tên file.

## Lưu ý

- Bước chỉnh ngày **ghi đè trực tiếp lên ảnh**, hãy backup trước. Tên file đổi lại được nhờ log; thông tin ngày cũ trong ảnh thì không.
- Chạy tay (không có `--apply` thì chỉ chạy thử):
  ```sh
  S=.agents/skills/event-photo-sort/scripts
  python3 $S/analyze.py input
  python3 $S/grid.py --dir input --by time
  python3 $S/offset.py --dir input --pair IMG_1001.JPG=HNG_2001.JPG --pair ...
  python3 $S/rename_by_time.py --dir input --date 2026:11:22 --shift "Canon EOS R6=-01:00:16" --invalid neighbor,modifydate
  python3 $S/set_date_from_name.py --dir input
  python3 $S/organize.py --dir input --segment "01_don-khach=08:00" --segment "02_khai-mac=09:00"
  ```

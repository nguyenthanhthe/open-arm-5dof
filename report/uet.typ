// Mẫu báo cáo theo lớp LaTeX `uetgraduation` (Lê Duy Quang, giấy phép MIT),
// viết lại cho Typst: khổ A4, lề trái 3 cm, phải 2 cm, trên 2.5 cm, dưới 3 cm;
// Times New Roman 13 pt; bìa khung đôi; chương, mục, hình, bảng và công thức
// đánh số theo chương. Dùng cho báo cáo môn học Các cơ cấu chấp hành Robot.

#let body-size = 13pt

// Khung đôi của trang bìa: nét 3 pt và nét 1 pt cách nhau 0.15 cm.
#let cover-frame = {
  place(top + left, dx: 2.5cm, dy: 2cm,
    rect(width: 21cm - 2.5cm - 1.5cm, height: 29.7cm - 2cm - 2.5cm, stroke: 3pt))
  place(top + left, dx: 2.65cm, dy: 2.15cm,
    rect(width: 21cm - 2.65cm - 1.65cm, height: 29.7cm - 2.15cm - 2.65cm, stroke: 1pt))
}

#let cover(
  course: "",
  title: "",
  supervisors: (),
  students: (),
  class: "",
  course-class: "",
  place-year: "",
) = {
  page(
    margin: (left: 3.2cm, right: 2.2cm, top: 2.8cm, bottom: 3.2cm),
    background: cover-frame,
    numbering: none,
    footer: none,
  )[
    #set par(first-line-indent: 0pt, justify: false, leading: 0.6em)
    #set align(center)
    #text(12pt, weight: "bold")[ĐẠI HỌC QUỐC GIA HÀ NỘI \ TRƯỜNG ĐẠI HỌC CÔNG NGHỆ]
    #v(1.1cm)
    #image("assets/uet-logo.pdf", width: 3.2cm)
    #v(0.9cm)
    #text(14pt, weight: "bold")[BÁO CÁO MÔN HỌC]
    #v(0.15cm)
    #text(16pt, weight: "bold", upper(course))
    #v(1.1cm)
    #text(12pt)[Đề tài]
    #v(0.15cm)
    #text(17.5pt, weight: "bold", upper(title))
    #v(1fr)
    #set align(left)
    #pad(left: 1.8cm, text(13pt, grid(
      columns: (5.2cm, 1fr),
      row-gutter: 0.8em,
      strong[Giảng viên hướng dẫn:], supervisors.join(linebreak()),
      strong[Sinh viên thực hiện:], students.join(linebreak()),
      strong[Lớp:], class,
      strong[Lớp học phần:], course-class,
    )))
    #v(1fr)
    #set align(center)
    #text(12pt, weight: "bold", upper(place-year))
  ]
}

// Trang không đánh số chương: tóm tắt, lời cảm ơn, danh mục...
#let front-page(title, body) = {
  pagebreak(weak: true)
  align(center, text(body-size, weight: "bold", upper(title)))
  v(0.6cm)
  body
}

// Ghi chú kế hoạch viết, chỉ hiện khi `draft: true`.
#let draft-state = state("draft", false)
#let plan(pages: none, status: none, sources: (), ..items) = context {
  if draft-state.get() {
    block(
      width: 100%,
      inset: 8pt,
      stroke: (left: 2pt + rgb("#b45309")),
      fill: rgb("#fff7ed"),
      breakable: true,
    )[
      #set par(first-line-indent: 0pt, justify: false)
      #set text(10.5pt)
      #text(weight: "bold", fill: rgb("#b45309"))[KẾ HOẠCH VIẾT]
      #if pages != none [ · khoảng #pages trang]
      #if status != none [ · trạng thái: #status]
      #list(..items.pos())
      #if sources.len() > 0 [*Nguồn:* #sources.map(s => raw(s)).join(", ")]
    ]
  }
}

// Khung hiển thị ảnh thực tế hoặc khung chờ ảnh chụp khi `enabled: false`.
#let photo-box(
  img-content: none,
  enabled: false,
  filename: "",
  hint: "",
  height: 4.6cm,
  width: 92%,
) = {
  if enabled and img-content != none {
    align(center, img-content)
  } else {
    align(center, block(
      width: width,
      height: height,
      stroke: (paint: rgb("#64748b"), thickness: 0.9pt, dash: "dashed"),
      radius: 4pt,
      fill: rgb("#f8fafc"),
      inset: 10pt,
    )[
      #set par(first-line-indent: 0pt, justify: false, leading: 0.45em)
      #set align(center + horizon)
      #text(10pt, weight: "bold", fill: rgb("#334155"))[KHUNG CHỜ ẢNH THỰC TẾ]
      #v(0.2em)
      #text(9.2pt, fill: rgb("#0f172a"), raw("report/assets/photos/" + filename))
      #v(0.3em)
      #text(9.2pt, style: "italic", fill: rgb("#475569"))[#hint]
    ])
  }
}

// Helper tạo figure loại `image` cho khung ảnh (luôn đánh số Hình x.y và vào Danh mục hình).
#let photo-figure(content, caption: none) = figure(
  content,
  kind: image,
  supplement: [Hình],
  caption: caption,
)

// Hộp lưu ý kỹ thuật gọn, sạch.
#let note-box(title: "Lưu ý kỹ thuật", body) = {
  block(
    width: 100%,
    inset: (x: 9pt, y: 7pt),
    stroke: (left: 2.2pt + rgb("#1d4ed8")),
    fill: rgb("#eff6ff"),
    radius: (right: 2pt),
    breakable: false,
  )[
    #set par(first-line-indent: 0pt, justify: true, leading: 0.48em)
    #set text(11pt)
    #text(weight: "bold", fill: rgb("#1e3a8a"))[#title: ]#body
  ]
}

// Khung đầu chương: người đọc lướt chỉ cần xem khung này.
#let y-chinh(body) = block(
  width: 100%,
  inset: (x: 11pt, y: 9pt),
  stroke: (left: 3pt + rgb("#0f766e")),
  fill: rgb("#f0fdfa"),
  breakable: false,
  below: 0.9em,
)[
  #set par(first-line-indent: 0pt, justify: true, leading: 0.52em)
  #set text(12pt)
  #text(weight: "bold", fill: rgb("#0f766e"))[Ý chính. ]#body
]

#let report(draft: false, body) = {
  set document(title: "Báo cáo môn học Các cơ cấu chấp hành Robot - open_arm_5dof")
  set page(
    paper: "a4",
    margin: (left: 3cm, right: 2cm, top: 2.3cm, bottom: 2.6cm),
    footer-descent: 0.45cm,
  )
  set text(font: "Times New Roman", size: body-size, lang: "vi")
  set par(
    justify: true,
    leading: 0.56em,
    spacing: 0.8em,
    first-line-indent: (amount: 1.4em, all: true),
  )
  set list(marker: ([–], [+], [•]), indent: 1.4em)
  set enum(indent: 1.4em)
  set math.equation(numbering: n => {
    let c = counter(heading).get().first()
    numbering("(1.1)", c, n)
  })
  draft-state.update(draft)

  // Chương, mục, tiểu mục: cân đối gọn trên A4.
  set heading(numbering: "1.1.")
  show heading: set par(first-line-indent: 0pt, justify: false)
  show heading.where(level: 1): it => {
    pagebreak(weak: true)
    counter(figure.where(kind: image)).update(0)
    counter(figure.where(kind: table)).update(0)
    counter(math.equation).update(0)
    set text(22pt, weight: "bold")
    if it.numbering != none {
      block(below: 0.25em)[Chương #counter(heading).get().first().]
    }
    block(below: 0.65cm, it.body)
  }
  show heading.where(level: 2): it => block(
    above: 0.78cm,
    below: 0.48em,
    sticky: true,
    text(15.5pt, weight: "bold")[#if it.numbering != none [#counter(heading).display() ]#it.body],
  )
  show heading.where(level: 3): it => block(
    above: 0.5cm,
    below: 0.4em,
    sticky: true,
    text(13.5pt, weight: "bold")[#if it.numbering != none [#counter(heading).display() ]#it.body],
  )

  // Hình và bảng đánh số theo chương; chú thích bảng ở trên, in đậm.
  let chapter-number = n => {
    let c = counter(heading).get().first()
    numbering("1.1", c, n)
  }
  set figure(numbering: chapter-number, gap: 0.5em)
  show figure: set block(above: 0.75em, below: 0.75em)
  show figure.where(kind: image): set figure(supplement: [Hình])
  show figure.where(kind: table): set figure(supplement: [Bảng])
  show figure.where(kind: table): set figure.caption(position: top)
  // Mặc định KHÔNG cho ngắt giữa bảng để tránh chú thích mồ côi.
  show figure.where(kind: table): set block(breakable: false)
  show figure.caption: it => {
    set text(10.8pt)
    set par(first-line-indent: 0pt, justify: false, leading: 0.42em)
    let label = [#it.supplement #context it.counter.display(it.numbering).]
    if it.kind == table { strong[#label #it.body] } else [#label #it.body]
  }
  set table(stroke: 0.5pt + rgb("#334155"), inset: (x: 4.5pt, y: 3.8pt))
  show table.cell.where(y: 0): set text(weight: "bold")
  show table: set text(10.2pt)
  show table: set par(first-line-indent: 0pt, justify: false, leading: 0.42em)

  // Khối mã nguồn cho phụ lục.
  show raw.where(block: true): it => block(
    width: 100%,
    fill: rgb("#f8fafc"),
    stroke: 0.5pt + rgb("#cbd5e1"),
    inset: 7pt,
    radius: 3pt,
    breakable: true,
    {
      set par(first-line-indent: 0pt, justify: false, leading: 0.38em)
      set text(size: 8.2pt, font: "DejaVu Sans Mono")
      it
    },
  )

  // Mục lục gọn, nằm trọn 1 trang A4 kể cả Phụ lục A/B/C.
  show outline.entry: set block(spacing: 0.30em)
  show outline.entry.where(level: 1): it => {
    if it.element.func() != heading { return it }
    set text(weight: "bold", size: 11.1pt)
    let prefix = if it.element.numbering != none [Chương #it.prefix() ] else []
    link(it.element.location(), block(above: 0.44em, below: 0.12em)[#prefix#it.body() #box(width: 1fr, it.fill) #it.page()])
  }
  show outline.entry.where(level: 2): set text(size: 10.3pt)
  show outline.entry.where(level: 3): set text(size: 9.7pt)
  body
}

// Chế độ phụ lục: đánh số heading không kèm "6.3.", bảng/hình đánh số A.1, A.2, B.1...
#let appendix-section(letter, title, body) = {
  pagebreak(weak: true)
  counter(figure.where(kind: image)).update(0)
  counter(figure.where(kind: table)).update(0)
  set heading(numbering: none)
  set figure(numbering: n => [#letter.#n])
  heading(level: 2, numbering: none)[Phụ lục #letter. #title]
  body
}

// Một dòng của danh mục ký hiệu và từ viết tắt (gọn để nằm trọn 1 trang A4).
#let abbreviations(..rows) = {
  set par(first-line-indent: 0pt, justify: false, leading: 0.36em)
  set text(size: 10.3pt)
  grid(
    columns: (2.7cm, 1fr),
    row-gutter: 0.40em,
    column-gutter: 0.35cm,
    ..rows.pos().map(r => (strong(r.at(0)), [#if r.at(1) != "" [#emph(r.at(1)) — ]#r.at(2)])).flatten(),
  )
}

// Phần thân: bắt đầu đánh số trang 1 ở Chương 1.
#let main-matter(body) = {
  set page(numbering: "1")
  counter(page).update(1)
  body
}


(() => {
  document.addEventListener("DOMContentLoaded", () => {
    if (!window.OpenCC) {
      console.error("OpenCC 加载失败")
      return
    }

    const toTraditional = OpenCC.Converter({
      from: "cn",
      to: "tw"
    })

    const storageKey = "rescue-site-language"

    let language = "cn"

    try {
      language = localStorage.getItem(storageKey) === "tw"
        ? "tw"
        : "cn"
    } catch (error) {
      console.warn("无法读取语言设置", error)
    }

    // 创建简繁切换按钮
    const switcher = document.createElement("div")
    switcher.id = "zh-switch"

    const cnButton = document.createElement("button")
    cnButton.type = "button"
    cnButton.textContent = "简"
    cnButton.setAttribute("aria-label", "简体中文")

    const twButton = document.createElement("button")
    twButton.type = "button"
    twButton.textContent = "繁"
    twButton.setAttribute("aria-label", "繁體中文")

    switcher.append(cnButton, twButton)
    document.body.append(switcher)

    // 保存原始简体文本，确保可以切换回来
    const textCache = new WeakMap()

    // 不修改捐款人昵称、查询结果和输入内容
    const excluded = [
      "script",
      "style",
      "textarea",
      "input",
      "code",
      "pre",
      "[contenteditable]",
      "[data-zh-ignore]",
      "#zh-switch",
      "#donor-result",
      "#gifts-tbody"
    ].join(",")

    function updatePage() {
      const walker = document.createTreeWalker(
        document.body,
        NodeFilter.SHOW_TEXT
      )

      let node

      while ((node = walker.nextNode())) {
        const parent = node.parentElement

        if (!parent || parent.closest(excluded)) {
          continue
        }

        const current = node.nodeValue
        const previous = textCache.get(node)

        const original =
          previous && current === previous.rendered
            ? previous.original
            : current

        const rendered =
          language === "tw"
            ? toTraditional(original)
            : original

        textCache.set(node, { original, rendered })

        if (current !== rendered) {
          node.nodeValue = rendered
        }
      }

      document.documentElement.lang =
        language === "tw" ? "zh-TW" : "zh-CN"

      cnButton.setAttribute(
        "aria-pressed",
        String(language === "cn")
      )

      twButton.setAttribute(
        "aria-pressed",
        String(language === "tw")
      )
    }

    // 自动处理网页后来加载的内容
    let scheduled = false

    function scheduleUpdate() {
      if (scheduled) return

      scheduled = true

      requestAnimationFrame(() => {
        scheduled = false
        updatePage()
      })
    }

    const observer = new MutationObserver(scheduleUpdate)

    observer.observe(document.body, {
      childList: true,
      characterData: true,
      subtree: true
    })

    function setLanguage(value) {
      language = value

      try {
        localStorage.setItem(storageKey, value)
      } catch (error) {
        console.warn("无法保存语言设置", error)
      }

      updatePage()
    }

    cnButton.addEventListener("click", () => {
      setLanguage("cn")
    })

    twButton.addEventListener("click", () => {
      setLanguage("tw")
    })

    updatePage()
  })
})()

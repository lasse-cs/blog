import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
    static targets = ["article", "indicator", "link"]

    static values = { fraction: Number }

    declare fractionValue: number
    declare readonly articleTarget: HTMLElement
    declare readonly indicatorTarget: HTMLElement
    declare readonly linkTargets: HTMLAnchorElement[]

    private markers: { heading: HTMLElement, marker: HTMLSpanElement }[] = []
    private observer = new ResizeObserver(() => this.measure())
    private start = 0
    private distance = 0

    connect() {
        for (const link of this.linkTargets) {
            const heading = document.getElementById(link.hash.slice(1))
            if (!heading || !this.articleTarget.contains(heading)) continue

            this.markers.push({ heading, marker: document.createElement("span") })
        }
        this.indicatorTarget.replaceChildren(...this.markers.map(({ marker }) => marker))

        this.observer.observe(this.articleTarget)
        this.observer.observe(this.element)
        this.measure()
    }

    disconnect() {
        this.observer.disconnect()
        this.markers = []
    }

    measure() {
        const article = this.articleTarget.getBoundingClientRect()
        this.start = article.top + window.scrollY
        this.distance = article.height - window.innerHeight
        this.indicatorTarget.hidden = this.distance <= 0
        if (this.distance <= 0) return

        for (const { heading, marker } of this.markers) {
            const offset = heading.getBoundingClientRect().top - article.top
            marker.hidden = offset <= 0 || offset >= article.height
            marker.dataset.position = String(offset / article.height)
        }
        this.update()
    }

    update() {
        if (this.distance <= 0) return
        const progress = (window.scrollY - this.start) / this.distance
        this.fractionValue = Math.max(0, Math.min(1, progress))
    }
}

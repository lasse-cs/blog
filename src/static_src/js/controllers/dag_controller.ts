import { Controller } from "@hotwired/stimulus";
import * as d3 from "d3";

type TaskNode = {
    label: string;
    column: number;
    row: number;
    requires: string[];
};

let nextMarkerId = 0;

export default class extends Controller {
    static targets = ["svgContainer"];

    declare readonly svgContainerTarget: HTMLElement;
    private observer?: ResizeObserver;
    private readonly markerId = `dag-arrow-${nextMarkerId++}`;

    connect() {
        const data = this.element.querySelector('script[type="application/json"]');
        if (!data) return;

        const nodes: TaskNode[] = JSON.parse(data.textContent);
        if (!nodes.length) return;

        const byLabel = new Map(nodes.map(node => [node.label, node]));
        const edges = nodes.flatMap(target => target.requires.map(label => ({
            source: byLabel.get(label)!,
            target,
        })));
        const rowHeight = 56;
        const height = (d3.max(nodes, node => node.row)! + 1) * rowHeight;
        const x = d3.scaleLinear().domain([0, d3.max(nodes, node => node.column)!]);
        const y = (node: TaskNode) => (node.row + 0.5) * rowHeight;

        const container = this.svgContainerTarget;
        container.replaceChildren();
        const svg = d3.select(container).append("svg")
            .attr("role", "img")
            .attr("height", height);
        svg.append("title").text("Task dependencies");
        svg.append("desc").text(nodes.map(node => node.requires.length
            ? `${node.label} requires ${node.requires.join(", ")}.`
            : `${node.label} can start immediately.`
        ).join(" "));
        svg.append("defs").append("marker")
            .attr("id", this.markerId)
            .attr("markerUnits", "userSpaceOnUse")
            .attr("markerWidth", 6)
            .attr("markerHeight", 6)
            .attr("refX", 6)
            .attr("refY", 3)
            .attr("orient", "auto")
            .append("path")
            .attr("class", "dag__arrow")
            .attr("d", "M0,0 L6,3 L0,6 Z");

        const links = svg.append("g").selectAll("path")
            .data(edges).join("path")
            .attr("class", "dag__edge")
            .attr("marker-end", `url(#${this.markerId})`);
        const tasks = svg.append("g").selectAll("g")
            .data(nodes).join("g");
        tasks.append("rect")
            .attr("class", "dag__node")
            .attr("x", -20).attr("y", -20)
            .attr("width", 40).attr("height", 40)
            .attr("rx", 4);
        tasks.append("text")
            .attr("text-anchor", "middle")
            .attr("dominant-baseline", "middle")
            .text(node => node.label);

        // Spread connections across each node in the order of the opposite ends.
        const outgoing = d3.group(edges, edge => edge.source);
        const incoming = d3.group(edges, edge => edge.target);
        for (const group of outgoing.values()) {
            group.sort((a, b) => a.target.row - b.target.row);
        }
        for (const group of incoming.values()) {
            group.sort((a, b) => a.source.row - b.source.row);
        }
        const port = (group: typeof edges, edge: typeof edges[number]) =>
            (group.indexOf(edge) - (group.length - 1) / 2) * 8;

        this.observer = new ResizeObserver(([entry]) => {
            const width = Math.max(300, Math.floor(entry.contentRect.width));
            svg.attr("width", width);
            x.range([24, width - 24]);
            tasks.attr("transform", node => `translate(${x(node.column)}, ${y(node)})`);
            links.attr("d", edge => {
                const { source, target } = edge;
                const start = x(source.column) + 20;
                const end = x(target.column) - 22;
                // Stay in the source lane until the last gap, e.g. E → I passes below B.
                const bend = x(target.column - 1) + 20;
                const mid = (bend + end) / 2;
                const from = y(source) + port(outgoing.get(source)!, edge);
                const to = y(target) + port(incoming.get(target)!, edge);
                return `M${start},${from} H${bend} C${mid},${from} ${mid},${to} ${end},${to}`;
            });
        });
        this.observer.observe(container);
    }

    disconnect() {
        this.observer?.disconnect();
    }
}

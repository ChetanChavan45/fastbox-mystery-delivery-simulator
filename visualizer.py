import math

class RouteVisualizer:
    def __init__(self, warehouses, agents, packages, routes, grid_width=60, grid_height=20):
        """
        :param warehouses: dict, e.g. {"W1": [x, y], ...}
        :param agents: dict, e.g. {"A1": [x, y], ...}
        :param packages: list of dict, e.g. [{"id": "P1", "warehouse": "W1", "destination": [x, y]}, ...]
        :param routes: dict, e.g. {"A1": [[x1,y1], [x2,y2], ...], ...}
        """
        self.warehouses = warehouses
        self.agents = agents
        self.packages = packages
        self.routes = routes
        self.grid_width = grid_width
        self.grid_height = grid_height

    def render(self):
        # Gather all coordinates to find bounding box
        coords = []
        for loc in self.warehouses.values():
            coords.append(loc)
        for loc in self.agents.values():
            coords.append(loc)
        for p in self.packages:
            coords.append(p["destination"])
        for agent_id, path in self.routes.items():
            for pnt in path:
                coords.append(pnt)

        if not coords:
            return "Empty simulator grid."

        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        
        # Add padding
        min_x = min_x - 5
        max_x = max_x + 5
        min_y = min_y - 5
        max_y = max_y + 5
        
        span_x = max(1.0, max_x - min_x)
        span_y = max(1.0, max_y - min_y)

        # Create empty grid
        grid = [[" " for _ in range(self.grid_width)] for _ in range(self.grid_height)]

        def to_grid(x, y):
            # Scale x to [0, grid_width - 1]
            col = int(((x - min_x) / span_x) * (self.grid_width - 1))
            # Scale y to [0, grid_height - 1]
            # Invert y so higher y values are at the top
            row = int((1.0 - ((y - min_y) / span_y)) * (self.grid_height - 1))
            # Clamp values
            col = max(0, min(self.grid_width - 1, col))
            row = max(0, min(self.grid_height - 1, row))
            return row, col

        # Plot routes (drawn first, so they appear in background)
        # Using cross-platform ASCII symbols to prevent encoding crashes
        agent_chars = {
            "A1": "~",
            "A2": "=",
            "A3": "-",
        }
        
        for a_id, path in self.routes.items():
            char = agent_chars.get(a_id, ".")
            for i in range(len(path) - 1):
                p1 = path[i]
                p2 = path[i+1]
                
                # Draw a line between p1 and p2 in grid coords
                r1, c1 = to_grid(p1[0], p1[1])
                r2, c2 = to_grid(p2[0], p2[1])
                
                # Bresenham's Line Algorithm
                dr = abs(r2 - r1)
                dc = abs(c2 - c1)
                sr = 1 if r1 < r2 else -1
                sc = 1 if c1 < c2 else -1
                err = dc - dr
                
                curr_r, curr_c = r1, c1
                while True:
                    if grid[curr_r][curr_c] == " ":
                        grid[curr_r][curr_c] = char
                    if curr_r == r2 and curr_c == c2:
                        break
                    e2 = 2 * err
                    if e2 > -dr:
                        err -= dr
                        curr_c += sc
                    if e2 < dc:
                        err += dc
                        curr_r += sr

        # Plot warehouses
        for w_id, loc in self.warehouses.items():
            r, c = to_grid(loc[0], loc[1])
            grid[r][c] = w_id  # If w_id is e.g. "W1", it will use 'W' and the next cell for '1'
            if c + 1 < self.grid_width:
                grid[r][c] = w_id[0]
                grid[r][c+1] = w_id[1] if len(w_id) > 1 else ""

        # Plot destinations
        for p in self.packages:
            loc = p["destination"]
            r, c = to_grid(loc[0], loc[1])
            p_id = p["id"]
            d_id = f"d{p_id[1:]}" if p_id.startswith("P") else p_id
            grid[r][c] = d_id[0]
            if c + 1 < self.grid_width and len(d_id) > 1:
                grid[r][c+1] = d_id[1]

        # Plot agent starting/ending positions
        for a_id, loc in self.agents.items():
            r, c = to_grid(loc[0], loc[1])
            grid[r][c] = a_id[0]
            if c + 1 < self.grid_width and len(a_id) > 1:
                grid[r][c+1] = a_id[1]

        # Render string with pure ASCII border to prevent Unicode encoding crashes
        border_top = "+" + "-" * self.grid_width + "+"
        border_bottom = "+" + "-" * self.grid_width + "+"
        
        output = [border_top]
        for row in grid:
            row_str = ""
            skip = False
            for col_idx, cell in enumerate(row):
                if skip:
                    skip = False
                    continue
                row_str += cell
            row_str = row_str[:self.grid_width].ljust(self.grid_width)
            output.append(f"|{row_str}|")
        output.append(border_bottom)
        
        # Legend
        legend = (
            f" LEGEND: Wx = Warehouses | Ax = Agents | dx = Package Destinations \n"
            f" ROUTES: A1 Route = ~ | A2 Route = = | A3 Route = - | Other = ."
        )
        output.append(legend)
        
        return "\n".join(output)

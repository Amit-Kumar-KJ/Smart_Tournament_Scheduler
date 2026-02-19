from ortools.sat.python import cp_model

def build_schedule(teams, slots, courts, min_games_per_team=2, rest_gap_slots=0):
    n = len(teams)
    S = len(slots)
    C = len(courts)

    pairs = [(i, j) for i in range(n) for j in range(i+1, n)]
    model = cp_model.CpModel()

    x = {}
    for (i, j) in pairs:
        for s in range(S):
            for c in range(C):
                x[(i, j, s, c)] = model.NewBoolVar(f"x_{i}_{j}_{s}_{c}")

    # each pair at most once
    for (i, j) in pairs:
        model.Add(sum(x[(i,j,s,c)] for s in range(S) for c in range(C)) <= 1)

    # one match per court per slot
    for s in range(S):
        for c in range(C):
            model.Add(sum(x[(i,j,s,c)] for (i,j) in pairs) <= 1)

    # team at most one match per slot
    for t in range(n):
        for s in range(S):
            involved = []
            for (i, j) in pairs:
                if i == t or j == t:
                    for c in range(C):
                        involved.append(x[(i,j,s,c)])
            model.Add(sum(involved) <= 1)

    # rest gap (optional)
    if rest_gap_slots > 0:
        for t in range(n):
            plays = []
            for s in range(S):
                vars_at_s = []
                for (i, j) in pairs:
                    if i == t or j == t:
                        for c in range(C):
                            vars_at_s.append(x[(i,j,s,c)])
                y = model.NewBoolVar(f"plays_{t}_{s}")
                model.Add(sum(vars_at_s) == 1).OnlyEnforceIf(y)
                model.Add(sum(vars_at_s) == 0).OnlyEnforceIf(y.Not())
                plays.append(y)

            for s in range(S):
                for k in range(1, rest_gap_slots+1):
                    if s+k < S:
                        model.Add(plays[s] + plays[s+k] <= 1)

    # min games per team
    games = []
    for t in range(n):
        g = model.NewIntVar(0, S, f"games_{t}")
        involved = []
        for (i, j) in pairs:
            if i == t or j == t:
                for s in range(S):
                    for c in range(C):
                        involved.append(x[(i,j,s,c)])
        model.Add(g == sum(involved))
        model.Add(g >= min_games_per_team)
        games.append(g)

    # maximize matches + balance games
    total = model.NewIntVar(0, S*C, "total")
    model.Add(total == sum(x[(i,j,s,c)] for (i,j) in pairs for s in range(S) for c in range(C)))

    max_g = model.NewIntVar(0, S, "max_g")
    min_g = model.NewIntVar(0, S, "min_g")
    model.AddMaxEquality(max_g, games)
    model.AddMinEquality(min_g, games)

    model.Maximize(total*1000 - (max_g - min_g)*10)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise ValueError("No feasible schedule with given slots/courts/constraints.")

    schedule = []
    for s in range(S):
        for c in range(C):
            for (i, j) in pairs:
                if solver.Value(x[(i,j,s,c)]) == 1:
                    schedule.append({
                        "slot": slots[s],
                        "court": courts[c],
                        "teamA": teams[i],
                        "teamB": teams[j],
                    })

    summary = {teams[t]: solver.Value(games[t]) for t in range(n)}
    return schedule, summary

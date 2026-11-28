from interp import value_of, variables_of, literals_of , clauses_of
from expr import Expr, Bool, Var, Not, And, Or



def solve(expr) : 
    vars = variables_of(expr) 
    n = len(vars)
    for i in range(2**n) : 
        env = {} 
        for j, var in enumerate(vars) : 
            env[var] = bool((i >> (n-j-1) ) & 1) 
        if value_of(expr, env) : 
            return env
    return None
    
def set_environment(expr : Expr) -> dict : 
    vars = variables_of(expr)
    env = {}
    for var in vars : 
        env[var] = None
    return env


"""
(P ∨ Q) ∧ ¬P

True, False, None, Any 

"""

# 값이 강제되는 리터럴을 찾는 함수
# None : 꼭 참이라고 할만한 값이 없음
def unit_literal(clause: list[Expr], env): 
    undecided = []

    for literal in clause: 
        value = value_of(literal, env) 
        if value is True : 
            return None  # 절이 이미 참이므로 강제할 값이 없음
        if value is None and literal not in undecided : 
            undecided.append(literal) 

    # 참인 항이 하나도 없었음. 
    # 미정인게 한개 일때 그 값을 강제할 수 있음. 
    # 두개 이상은 또 강제할 수 없음.
    if len(undecided) ==1 : 
        return undecided[0]
    return None 

# env에 대입하는 함수
def assign_literal(literal, env, value=True) : 
    match literal : 
        case Var(name) : 
            env[name] = value
        case Not(inner) :
            assign_literal(inner, env, not value) 
        case _ : 
            raise ValueError(f"변수에 대입할 수 없는 리터럴: {literal}" )


# 새로 강제되는 값이 없을 때까지 전파하기 

"""
(P or Q) and not P 
위 식을 풀기 위해서는 뒤에 not P를 봐야 P가 Flase로 강제됨을 알 수 있다. 
그래야 Q가 True임이 강제 된다. 
"""
def propagte(clauses, env) : 
    while True : 
        changed = False 

        for clause in clauses : 
            if all(value_of(lit, env) is False for lit in clause): 
                return False # 이 절이 전부 거짓이므로 거짓임 

            forced = unit_literal(clause, env) 
            if forced is not None : 
                assign_literal(forced, env) 
                changed = True 
        if not changed: 
            return True # 지금까진 충돌없이 전파가 끝났음을 의미 


# backtracking 
# 탐색하고 남은 변수로 분기하고 안되면 돌아오기 

def search(clauses, env) : 
    if not propagte(clauses, env) : 
        return None 

    all_satisfied = all ( 
        any(value_of(lit, env) is True for lit in clause 
        )for clause in clauses
    )

    if all_satisfied : #모든 절이 참일 때 
        return { name : value is True for name, value in env.items()}

    name = next(name for name, value in env.items() if value is None)

    for guess in (True, False):
        branch = env.copy()
        branch[name] = guess
        result = search(clauses, branch)
        if result is not None:
            return result

    return None


def dpll(expr: Expr, env=None):
    initial = set_environment(expr)
    if env is not None:
        initial.update(env)
    return search(clauses_of(expr), initial)




if __name__ == "__main__":
    # (P ∨ Q) ∧ ¬P
    formula = And( Or(Var("P"), Var("Q")), Not(Var("P")) )
    result = dpll(formula)
    if result is not None : 
        print("SAT:", result)
    else : 
        print("UNSAT")
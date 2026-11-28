from expr import Expr, Bool, Var, Not, And, Or 


def value_of(expr : Expr, env = {}) -> bool:
    match expr: 
        case Bool(value):
            return value
        case Var(name): 
            return env[name]
        case Not(expr): 
            ret = value_of(expr, env)
            if ret == None : return None 
            else : 
                return not ret
        case And(left, right): 
            l_var = value_of(left, env)
            r_var = value_of(right, env)
            return l_var and r_var
        case Or(left, right):
            l_var = value_of(left, env)
            r_var = value_of(right, env)
            return l_var or r_var
        case _:
            raise ValueError(f"Unknown expression: {expr}")

def variables_of(expr : Expr) -> set[str]:
    match expr: 
        case Bool(_) : return set()
        case Var(name) : return {name}
        case Not(expr) : return variables_of(expr)
        case And(left, right) : return variables_of(left) | variables_of(right) # 여기서 원소들이 합집합으로 합쳐짐
        case Or(left, right) : return variables_of(left) | variables_of(right)
        case _ : raise ValueError(f"Unknown expression: {expr}")

# 절에서 리터럴들을 꺼내는 함수
def literals_of(expr : Expr) -> list[Expr]:
    match expr: 
        case Or(left, right) : 
            return literals_of(left) + literals_of(right)
        case Var() | Not() | Bool() : 
            return [expr]
        case _ : raise ValueError(f"Unknown expression: {expr}")

# CNF 식을 절 단위로 나누는 함수 

def clauses_of(expr:Expr) -> list[list[Expr]] : 
    match expr: 
        case And( left, right ): 
            return clauses_of(left) + clauses_of(right)
        case _ : 
            return [literals_of(expr)]

if __name__ == "__main__":
    # (P ∨ Q) ∧ ¬P
    formula = And( Or(Var("P"), Var("Q")), Not(Var("P")) )
    env = {"P": True, "Q": False}

    print(variables_of(formula))  # {'P', 'Q'}
    print(literals_of(formula.right ))
    print(value_of(formula, {"P": False, "Q": True}))   # True
    print(value_of(formula, {"P": True,  "Q": True}))   # False
    print(value_of(formula, {"P": False, "Q": False}))  # False
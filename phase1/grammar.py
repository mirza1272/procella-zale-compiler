# This file stores the formal BNF grammar of Zale, its ambiguity
# resolutions, and its Chomsky hierarchy classification.

START_SYMBOL = "<program>"

# Non-terminal -> list of right-hand side alternatives (epsilon written as "EPSILON").
BNF_PRODUCTIONS = {
    "<program>": ["<func_list> START <block>"],
    "<func_list>": ["<func_decl> <func_list>", "EPSILON"],
    "<func_decl>": ["FUNC <return_type> ID ( <param_list_opt> ) <block>"],
    "<return_type>": ["<type>", "VOID"],
    "<type>": ["INT", "FLOAT", "CHAR", "STRING", "BOOL"],
    "<param_list_opt>": ["<param_list>", "EPSILON"],
    "<param_list>": ["<param>", "<param> , <param_list>"],
    "<param>": ["<type> ID", "<type> ID [ ]"],
    "<block>": ["{ <stmt_list> }"],
    "<stmt_list>": ["<stmt> <stmt_list>", "EPSILON"],
    "<stmt>": [
        "<var_decl>",
        "<array_decl>",
        "<assign_stmt>",
        "<if_stmt>",
        "<switch_stmt>",
        "<while_stmt>",
        "<do_while_stmt>",
        "<for_stmt>",
        "<func_call_stmt>",
        "<return_stmt>",
        "<break_stmt>",
        "<input_stmt>",
        "<output_stmt>",
        "<block>",
    ],
    "<var_decl>": ["<type> ID ;", "<type> ID = <expr> ;"],
    "<array_decl>": [
        "<type> ID [ INT_LIT ] ;",
        "<type> ID [ INT_LIT ] = { <expr_list> } ;",
        "<type> ID [ ] = { <expr_list> } ;",
    ],
    "<assign_stmt>": ["<assign_expr> ;"],
    "<assign_expr>": ["<lvalue> <assign_op> <expr>"],
    "<lvalue>": ["ID", "ID [ <expr> ]"],
    "<assign_op>": ["=", "+=", "-=", "*=", "/=", "%="],
    "<if_stmt>": [
        "IF ( <expr> ) <block>",
        "IF ( <expr> ) <block> ELSE <block>",
        "IF ( <expr> ) <block> ELSE <if_stmt>",
    ],
    "<switch_stmt>": ["SWITCH ( <expr> ) { <case_list> <default_opt> }"],
    "<case_list>": ["<case_clause> <case_list>", "<case_clause>"],
    "<case_clause>": ["CASE <literal> : <stmt_list>"],
    "<default_opt>": ["DEFAULT : <stmt_list>", "EPSILON"],
    "<while_stmt>": ["WHILE ( <expr> ) <block>"],
    "<do_while_stmt>": ["DO <block> WHILE ( <expr> ) ;"],
    "<for_stmt>": ["FOR ( <for_init_opt> ; <expr_opt> ; <for_update_opt> ) <block>"],
    "<for_init_opt>": ["<type> ID = <expr>", "<assign_expr>", "EPSILON"],
    "<expr_opt>": ["<expr>", "EPSILON"],
    "<for_update_opt>": ["<assign_expr>", "EPSILON"],
    "<func_call_stmt>": ["<func_call> ;"],
    "<func_call>": ["ID ( <arg_list_opt> )"],
    "<arg_list_opt>": ["<expr_list>", "EPSILON"],
    "<expr_list>": ["<expr>", "<expr> , <expr_list>"],
    "<return_stmt>": ["RETURN ;", "RETURN <expr> ;"],
    "<break_stmt>": ["BREAK ;"],
    "<input_stmt>": ["INPUT ( <lvalue> ) ;"],
    "<output_stmt>": ["PRINT ( <expr_list> ) ;"],
    "<expr>": ["<or_expr>"],
    "<or_expr>": ["<or_expr> OR <and_expr>", "<and_expr>"],
    "<and_expr>": ["<and_expr> AND <not_expr>", "<not_expr>"],
    "<not_expr>": ["NOT <not_expr>", "<rel_expr>"],
    "<rel_expr>": ["<add_expr> <rel_op> <add_expr>", "<add_expr>"],
    "<rel_op>": [">", "<", ">=", "<=", "==", "!="],
    "<add_expr>": ["<add_expr> + <mul_expr>", "<add_expr> - <mul_expr>", "<mul_expr>"],
    "<mul_expr>": [
        "<mul_expr> * <unary_expr>",
        "<mul_expr> / <unary_expr>",
        "<mul_expr> % <unary_expr>",
        "<unary_expr>",
    ],
    "<unary_expr>": ["- <unary_expr>", "<primary>"],
    "<primary>": ["( <expr> )", "<literal>", "<func_call>", "<array_access>", "ID"],
    "<array_access>": ["ID [ <expr> ]"],
    "<literal>": ["INT_LIT", "FLOAT_LIT", "CHAR_LIT", "STRING_LIT", "TRUE", "FALSE"],
}

# Chomsky hierarchy classification for Zale's syntax grammar.
CHOMSKY_CLASSIFICATION = {
    "type": "Type-2 (Context-Free Grammar)",
    "justification": (
        "Every production has a single non-terminal on the left-hand side "
        "and a sequence of terminals and non-terminals on the right-hand side. "
        "It is not Type-3 (Regular) because Zale allows nested blocks, "
        "parenthesized expressions, and nested control structures."
    ),
}

# Summary of ambiguities resolved in the BNF grammar.
AMBIGUITY_RESOLUTIONS = {
    "expression_precedence": (
        "Expressions are split into layered non-terminals (<or_expr> down to <primary>) "
        "so operator precedence and associativity are fixed directly in the grammar."
    ),
    "dangling_else": (
        "IF and ELSE branches require { ... } blocks, so every inner IF is closed by '}' "
        "and an ELSE always pairs unambiguously with its matching IF."
    ),
}

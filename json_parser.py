import re

class JSONParserError(Exception):
    pass

class CustomJSONParser:
    def __init__(self):
        self.tokens = []
        self.index = 0

    def parse(self, text):
        self.tokenize(text)
        self.index = 0
        if not self.tokens:
            raise JSONParserError("Empty JSON input")
        result = self.parse_value()
        if self.index < len(self.tokens):
            raise JSONParserError(f"Trailing tokens found at index {self.index}")
        return result

    def tokenize(self, text):
        token_specification = [
            ('NUMBER',   r'-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?'),
            ('STRING',   r'"(?:[^"\\]|\\.)*"'),
            ('TRUE',     r'true'),
            ('FALSE',    r'false'),
            ('NULL',     r'null'),
            ('LBRACE',   r'\{'),
            ('RBRACE',   r'\}'),
            ('LBRACKET', r'\['),
            ('RBRACKET', r'\]'),
            ('COLON',    r':'),
            ('COMMA',    r','),
            ('SKIP',     r'[ \t\r\n]+'),
            ('MISMATCH', r'.'),
        ]
        tok_regex = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in token_specification)
        for mo in re.finditer(tok_regex, text):
            kind = mo.lastgroup
            value = mo.group()
            if kind == 'SKIP':
                continue
            elif kind == 'MISMATCH':
                raise JSONParserError(f"Unexpected character: {value}")
            else:
                self.tokens.append((kind, value))

    def parse_value(self):
        if self.index >= len(self.tokens):
            raise JSONParserError("Unexpected end of input")
        
        kind, value = self.tokens[self.index]
        
        if kind == 'STRING':
            self.index += 1
            # Unescape string
            s = value[1:-1]
            # Basic unescaping
            escapes = {'\\n': '\n', '\\r': '\r', '\\t': '\t', '\\\\': '\\', '\\"': '"', '\\/': '/'}
            for esc, char in escapes.items():
                s = s.replace(esc, char)
            return s
        
        elif kind == 'NUMBER':
            self.index += 1
            if '.' in value or 'e' in value or 'E' in value:
                return float(value)
            return int(value)
        
        elif kind == 'TRUE':
            self.index += 1
            return True
            
        elif kind == 'FALSE':
            self.index += 1
            return False
            
        elif kind == 'NULL':
            self.index += 1
            return None
            
        elif kind == 'LBRACKET':
            return self.parse_array()
            
        elif kind == 'LBRACE':
            return self.parse_object()
            
        else:
            raise JSONParserError(f"Unexpected token kind: {kind} ('{value}')")

    def parse_array(self):
        # Consume LBRACKET
        self.index += 1
        arr = []
        
        if self.index < len(self.tokens) and self.tokens[self.index][0] == 'RBRACKET':
            self.index += 1
            return arr
            
        while True:
            val = self.parse_value()
            arr.append(val)
            
            if self.index >= len(self.tokens):
                raise JSONParserError("Unclosed array")
                
            kind, value = self.tokens[self.index]
            if kind == 'RBRACKET':
                self.index += 1
                break
            elif kind == 'COMMA':
                self.index += 1
            else:
                raise JSONParserError(f"Expected ',' or ']' in array, got '{value}'")
                
        return arr

    def parse_object(self):
        # Consume LBRACE
        self.index += 1
        obj = {}
        
        if self.index < len(self.tokens) and self.tokens[self.index][0] == 'RBRACE':
            self.index += 1
            return obj
            
        while True:
            if self.index >= len(self.tokens):
                raise JSONParserError("Unclosed object")
                
            kind, key_val = self.tokens[self.index]
            if kind != 'STRING':
                raise JSONParserError(f"Expected string key in object, got '{key_val}'")
                
            self.index += 1
            # Unescape key string
            key = key_val[1:-1]
            escapes = {'\\n': '\n', '\\r': '\r', '\\t': '\t', '\\\\': '\\', '\\"': '"', '\\/': '/'}
            for esc, char in escapes.items():
                key = key.replace(esc, char)
                
            if self.index >= len(self.tokens) or self.tokens[self.index][0] != 'COLON':
                raise JSONParserError("Expected ':' after key in object")
                
            self.index += 1 # consume COLON
            
            val = self.parse_value()
            obj[key] = val
            
            if self.index >= len(self.tokens):
                raise JSONParserError("Unclosed object")
                
            kind, value = self.tokens[self.index]
            if kind == 'RBRACE':
                self.index += 1
                break
            elif kind == 'COMMA':
                self.index += 1
            else:
                raise JSONParserError(f"Expected ',' or '}}' in object, got '{value}'")
                
        return obj

def parse_json(text):
    """
    Parses JSON text using CustomJSONParser with fallback to built-in json module if custom fails.
    """
    try:
        parser = CustomJSONParser()
        return parser.parse(text)
    except Exception as e:
        # Fallback to python json module
        import json
        return json.loads(text)

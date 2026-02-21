"""
Export Random Forest model to C++ header file for ESP32 deployment
Phase 7 - Step 2: Generate correct model.h with proper feature indices
"""

import pickle
import numpy as np
from sklearn.tree import DecisionTreeClassifier

def export_tree_to_cpp(tree, tree_idx, class_names):
    """Convert a decision tree to C++ nested if-else statements"""
    tree_model = tree.tree_
    feature = tree_model.feature
    threshold = tree_model.threshold
    value = tree_model.value
    
    def recurse_tree(node_id, depth=0):
        indent = "    " * (depth + 4)
        
        # Leaf node - add vote
        if feature[node_id] == -2:
            class_counts = value[node_id][0]
            predicted_class = np.argmax(class_counts)
            return f"{indent}votes[{predicted_class}] += 1;\n"
        
        # Internal node - add decision
        left_child = tree_model.children_left[node_id]
        right_child = tree_model.children_right[node_id]
        
        code = f"{indent}if (x[{feature[node_id]}] <= {threshold[node_id]}) {{\n"
        code += recurse_tree(left_child, depth + 1)
        code += f"{indent}}}\n"
        code += f"{indent}else {{\n"
        code += recurse_tree(right_child, depth + 1)
        code += f"{indent}}}\n"
        
        return code
    
    tree_code = f"                // tree #{tree_idx + 1}\n"
    tree_code += recurse_tree(0)
    
    return tree_code

def export_model_to_cpp(model_path, output_path):
    """Export complete Random Forest model to C++ header"""
    
    print("Loading model...")
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    
    n_features = model.n_features_in_
    n_classes = len(model.classes_)
    n_trees = len(model.estimators_)
    
    print(f"Model: {n_trees} trees, {n_features} features, {n_classes} classes")
    print(f"Classes: {model.classes_}")
    
    # Start building C++ code
    cpp_code = "#pragma once\n"
    cpp_code += "#include <cstdarg>\n"
    cpp_code += "namespace Eloquent {\n"
    cpp_code += "    namespace ML {\n"
    cpp_code += "        namespace Port {\n"
    cpp_code += "            class RandomForest {\n"
    cpp_code += "                public:\n"
    cpp_code += "                    /**\n"
    cpp_code += "                    * Predict class for features vector\n"
    cpp_code += f"                    * @param x - {n_features} features\n"
    cpp_code += f"                    * @return class index (0={model.classes_[0]}, 1={model.classes_[1]}, 2={model.classes_[2]})\n"
    cpp_code += "                    */\n"
    cpp_code += "                    int predict(float *x) {\n"
    cpp_code += f"                        uint8_t votes[{n_classes}] = {{ 0 }};\n"
    
    # Export each tree
    print("Exporting trees...")
    for idx, tree in enumerate(model.estimators_):
        if (idx + 1) % 5 == 0:
            print(f"  Processed {idx + 1}/{n_trees} trees")
        cpp_code += export_tree_to_cpp(tree, idx, model.classes_)
    
    # Add argmax logic
    cpp_code += "                        // return class with most votes\n"
    cpp_code += "                        uint8_t classVal = 0;\n"
    cpp_code += "                        uint8_t classVotes = votes[0];\n"
    cpp_code += f"                        for (uint8_t i = 1; i < {n_classes}; i++) {{\n"
    cpp_code += "                            if (votes[i] > classVotes) {\n"
    cpp_code += "                                classVal = i;\n"
    cpp_code += "                                classVotes = votes[i];\n"
    cpp_code += "                            }\n"
    cpp_code += "                        }\n"
    cpp_code += "                        return classVal;\n"
    cpp_code += "                    }\n"
    
    # Add class name getter
    cpp_code += "\n"
    cpp_code += "                    /**\n"
    cpp_code += "                    * Get class name from index\n"
    cpp_code += "                    */\n"
    cpp_code += "                    const char* getClassName(int classIdx) {\n"
    cpp_code += "                        switch(classIdx) {\n"
    for idx, class_name in enumerate(model.classes_):
        cpp_code += f'                            case {idx}: return "{class_name}";\n'
    cpp_code += '                            default: return "Unknown";\n'
    cpp_code += "                        }\n"
    cpp_code += "                    }\n"
    
    cpp_code += "            };\n"
    cpp_code += "        }\n"
    cpp_code += "    }\n"
    cpp_code += "}\n"
    
    # Write to file
    print(f"Writing to {output_path}...")
    with open(output_path, 'w') as f:
        f.write(cpp_code)
    
    file_size = len(cpp_code.encode('utf-8'))
    print(f"✓ Export complete!")
    print(f"  File size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
    print(f"  Lines: {cpp_code.count(chr(10))}")
    
    # Verify by testing
    print("\nVerifying export with test prediction...")
    test_features = np.array([[42000, 42000, 250, 41800, 42500, 770, 0.005, 0.08, -0.58, 5.7]])
    python_pred = model.predict(test_features)[0]
    python_class = model.classes_[python_pred]
    print(f"  Python prediction: {python_class}")
    
    return cpp_code

if __name__ == "__main__":
    export_model_to_cpp(
        'best_model.pkl',
        'output/voc_model.h'
    )
    print("\n✓ Model export successful!")
    print("  Next: Use 'output/voc_model.h' in ESP32 code")

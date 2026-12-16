package badfixture;

import java.util.List;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToMany;

import com.interxlab.frame.sample.entity.Category;

@Entity
public class Basket {

    @Id
    private Long id;

    @OneToMany
    @JoinColumn(name = "basket_id")
    private List<Category> categories;
}
